param(
 [string]$Base = (Join-Path $PSScriptRoot 'entradas\base_tratada_outubro.csv'),
 [string]$Modelo = (Join-Path (Split-Path $PSScriptRoot) 'AnalisePreco01a31_out.xlsx'),
 [string]$Competencia = '2026-10',
 [string]$FretesDe = '',
 [switch]$FreteSimplificado,
 [switch]$ValidarEntrada,
 [switch]$ModoPreenchimento,
 [string]$DataInicio='',
 [string]$DataFim='',
 [string]$SaidaDir=''
)
$ErrorActionPreference='Stop'
$culture=[Globalization.CultureInfo]::InvariantCulture
$homeOut=if($SaidaDir){[IO.Path]::GetFullPath($SaidaDir)}else{Join-Path $PSScriptRoot 'saidas'}
New-Item -ItemType Directory -Force -Path $homeOut | Out-Null
$stamp=Get-Date -Format 'yyyyMMdd_HHmmss_fff'
$output=Join-Path $homeOut "AnalisePreco_GERADA_${Competencia}_${stamp}.xlsx"
$log=Join-Path $homeOut "geracao_${stamp}.log"
function Log([string]$s){$line="$(Get-Date -Format HH:mm:ss) $s";Write-Host $line;Add-Content -LiteralPath $log -Value $line -Encoding UTF8}
function Num($v){if($null -eq $v -or "$v" -eq ''){return $null};return [double]::Parse("$v",$culture)}
function Id($v){$s="$v".Trim();if($s -match '^\d+(\.0+)?$'){return ([decimal]::Parse($s,$culture)).ToString('0',$culture)};return $s}
function SafeText($v){$s="$v";if($s -match '^[=+@-]'){return "'$s"};return $s}
function SharedHash($path){
 $s=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete));$h=[Security.Cryptography.SHA256]::Create()
 try{return ([BitConverter]::ToString($h.ComputeHash($s))).Replace('-','')}finally{$s.Dispose();$h.Dispose()}
}
function SharedCopy($source,$destination){
 $s=[IO.File]::Open($source,[IO.FileMode]::Open,[IO.FileAccess]::Read,([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete));$d=[IO.File]::Open($destination,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::ReadWrite)
 try{$s.CopyTo($d)}finally{$s.Dispose();$d.Dispose()}
}
function NF($r){return "$($r.empresa_contexto)|$($r.unidade_documento)|$($r.serie)|$($r.nota_numero)|$($r.data.Substring(0,4))"}
function ItemKey($u,$s,$n,$p,$c,$pedido,$cfop,$date,$peso){return "$(Id $u)|$(Id $s)|$(Id $n)|$(Id $p)|$(Id $c)|$(Id $pedido)|$cfop|$date|$(([double]$peso).ToString('0.########',$culture))"}
function Col([int]$n){$s='';while($n -gt 0){$n--;$s=[char](65+($n%26))+$s;$n=[math]::Floor($n/26)};return $s}
function WriteGroup($sheet,$col,$indices,$value){
 $parts=[Collections.Generic.List[string]]::new();$first=-1;$last=-1
 foreach($row in $indices){
  if($first -lt 0){$first=$row;$last=$row;continue}
  if($row -eq $last+1){$last=$row;continue}
  $parts.Add("${col}${first}:${col}${last}");$first=$row;$last=$row
 }
 if($first -ge 0){$parts.Add("${col}${first}:${col}${last}")}
 foreach($part in $parts){
  try{
   if($value -is [string] -and $value.StartsWith('=')){$sheet.Range($part).FormulaR1C1=[string]$value}
   else{$sheet.Range($part).Value(10)=[System.Management.Automation.PSObject]::AsPSObject($value).BaseObject}
  }catch{throw "Gravação $($sheet.Name)!${part}: $value - $($_.Exception.Message)"}
 }
}
if($Competencia -notmatch '^2026-(0[1-9]|1[0-2])$'){throw 'Competencia invalida.'}
if($Competencia -notin @('2026-10','2026-11') -and !$ModoPreenchimento){throw 'Outros meses exigem ModoPreenchimento.'}
$previaNovembro=($Competencia -eq '2026-11') -or $ModoPreenchimento
if($previaNovembro){$FreteSimplificado=$true}
$inicioMes=[datetime]::ParseExact($Competencia+'-01','yyyy-MM-dd',$culture)
$fimMes=$inicioMes.AddMonths(1).AddDays(-1)
if($DataInicio){$inicioMes=[datetime]::ParseExact($DataInicio,'yyyy-MM-dd',$culture)}
if($DataFim){$fimMes=[datetime]::ParseExact($DataFim,'yyyy-MM-dd',$culture)}
if($inicioMes -gt $fimMes -or $inicioMes.ToString('yyyy-MM') -ne $Competencia -or $fimMes.ToString('yyyy-MM') -ne $Competencia){throw 'Periodo invalido.'}
if(!(Test-Path -LiteralPath $Base) -or !(Test-Path -LiteralPath $Modelo)){throw 'Base ou modelo não encontrado.'}
if(!$FretesDe -and !$ModoPreenchimento){
 $lastReceipt=Get-ChildItem -LiteralPath $homeOut -Filter 'conferencia_*.json'|Sort-Object Name|Select-Object -Last 1
 if($lastReceipt){
  $lastResult=Get-Content -LiteralPath $lastReceipt.FullName -Raw -Encoding UTF8|ConvertFrom-Json
  if($lastResult.competencia -eq $Competencia -and (Test-Path -LiteralPath $lastResult.arquivo)){
   $candidate=[IO.Path]::GetFullPath([string]$lastResult.arquivo)
   if(!$candidate.StartsWith(([IO.Path]::GetFullPath($homeOut)+[IO.Path]::DirectorySeparatorChar),[StringComparison]::OrdinalIgnoreCase)){throw 'Origem anterior fora da pasta de saídas.'}
   $FretesDe=$candidate
  }
 }
}
$modelHash=SharedHash $Modelo
$primeiraLinha=[IO.File]::ReadLines($Base)|Select-Object -First 1
$delimitador=if($primeiraLinha -match '^id,'){','}else{';'}
$rows=@(Import-Csv -LiteralPath $Base -Delimiter $delimitador -Encoding UTF8)
if($rows.Count -eq 0 -or $rows.Count -gt 70000){throw 'Base vazia ou acima de 70 mil itens.'}
$required='empresa_contexto','unidade_documento','serie','nota_numero','data','produto','cliente','peso','frete','frete_kg','vendedor','valor_total_faturado','cond_pag_nota'
foreach($key in $required){if($key -notin $rows[0].PSObject.Properties.Name){throw "Coluna ausente: $key"}}
foreach($r in $rows){if($r.data -notmatch "^$Competencia-\d{2}$" -or $r.unidade_documento -notin @('10','111','180','102')){throw 'Data/unidade fora do modelo.'}}
$byNF=@{};foreach($r in $rows){$key=NF $r;if(!$byNF.ContainsKey($key)){$byNF[$key]=[Collections.Generic.List[object]]::new()};$byNF[$key].Add($r)}
$groups=@('FaturamentoANeRA','FaturamentoRN','FaturamentoJA')
$data=@{FaturamentoANeRA=@($rows|Where-Object unidade_documento -In @('10','111'));FaturamentoRN=@($rows|Where-Object unidade_documento -EQ '180');FaturamentoJA=@($rows|Where-Object unidade_documento -EQ '102')}
$fields=@('vendedor','vendedor_nome','data','mes','devolucao','unidade_documento','serie','nota_numero','pedido','oc_principal','redespacho','romaneio','frete','cliente','rede','razao_social','tipo_de_cliente','rota_cliente','rota_pedido','cidade','uf','ramo_ativ','produto','produto_descricao','um','familia','cfop','cfop_descricao','volumes','peso','lista','ocorr','pre_base','preco_praticado','valor_produto','desconto_comercial','valor_total_faturado','desc_finan','frete_kg','nota_refaturada','romaneio_refaturada','nota_devolucao','cliente_original','cond_pag_cliente','cond_pag_nota')
$numeric=@('vendedor','mes','unidade_documento','pedido','redespacho','romaneio','frete','cliente','rede','rota_cliente','rota_pedido','produto','volumes','peso','pre_base','preco_praticado','valor_produto','desconto_comercial','valor_total_faturado','desc_finan','frete_kg')
foreach($r in $rows){foreach($field in $numeric){$v=Num $r.$field;if($null -ne $v -and ([double]::IsNaN($v) -or [double]::IsInfinity($v))){throw "Número inválido em $field"}}}
if($ValidarEntrada){@{validacao='OK';competencia=$Competencia;itens=$rows.Count;nfs=$byNF.Count;delimitador=$delimitador}|ConvertTo-Json -Compress;return}
$excel=$null;$book=$null;$previous=$null;$completed=$false
try{
 Log "Iniciando: $($rows.Count) itens; $($byNF.Count) NFs. Modelo aberto apenas pela cópia."
 if($FretesDe){Log 'Fretes salvos da geração anterior serão reutilizados somente se identificação e pesos conferirem.'}
 SharedCopy $Modelo $output
 $excel=New-Object -ComObject Excel.Application
 $excel.Visible=$false;$excel.DisplayAlerts=$false;$excel.EnableEvents=$false;$excel.AskToUpdateLinks=$false;$excel.AutomationSecurity=3
 $blank=$excel.Workbooks.Add();$excel.Calculation=-4135
 $book=$excel.Workbooks.Open($output,0,$false)
 $blank.Close($false)
 $excel.CalculateBeforeSave=$false
 $links=@($book.LinkSources(1))
 $sheetsBefore=@();foreach($s in $book.Worksheets){$sheetsBefore+=$s.Name}
 $connectionsBefore=@();foreach($connection in $book.Connections){$connectionsBefore+=$connection.Name}
 $jaRate=$book.Worksheets.Item('FaturamentoJA').Range('AU7').Value2
 $savedFreights=@{}
 if($FretesDe){
  if([IO.Path]::GetFullPath($FretesDe) -eq [IO.Path]::GetFullPath($output)){throw 'Origem de fretes coincide com saída.'}
  $previous=$excel.Workbooks.Open([IO.Path]::GetFullPath($FretesDe),0,$true)
  $ws=$previous.Worksheets.Item('Fretes_Preenchimento');$last=$ws.Cells.Item(1048576,1).End(-4162).Row
  if($last -ge 6){$v=$ws.Range("A6:L$last").Value2;for($i=1;$i -le $last-5;$i++){if($null -ne $v[$i,9] -and "$($v[$i,9])" -ne ''){$savedFreights["$($v[$i,1])"]=@($v[$i,9],$v[$i,12])}}}
  $previous.Close($false);$previous=$null
 }
 $caps=@{};$olds=@{};$widths=@{}
 # Crescer antes de capturar fórmulas: o Excel ajusta referências entre as abas.
 foreach($name in $groups){
  $ws=$book.Worksheets.Item($name);$total=$ws.Cells.Item(1048576,31).End(-4162).Row
  if($total -lt 8 -or "$($ws.Cells.Item($total,31).Formula)" -notmatch '^=SUM\('){throw "Rodapé inesperado em $name"}
  $old=$total-7;$n=$data[$name].Count;$olds[$name]=$old;$caps[$name]=[math]::Max($old,$n)
  $widths[$name]=$ws.Cells.Item(6,256).End(-4159).Column
  if($n -gt $old){
   # O modelo possui formatação até perto da linha 1 milhão. Só a cópia
   # é limpa abaixo da área de dados, após conferir ausência de conteúdo.
   $lastUsed=$ws.UsedRange.Row+$ws.UsedRange.Rows.Count-1
   if($lastUsed+$n-$old -gt 1048576){
    $tail=$ws.Range("A70001:$(Col $widths[$name])1048576")
    $real=$null;try{$real=$tail.Find('*',[Type]::Missing,-4123,2,1,1,$false)}catch{}
    if($null -ne $real){throw "Há conteúdo fora da área suportada em $name; não apagar."}
    $ws.Rows.Item('70001:1048576').Delete() | Out-Null
   }
   # Inserir DENTRO do intervalo de dados faz o Excel ampliar SUM/SUMIFS e
   # referências das outras abas. Inserir na linha do total deixaria o fim antigo.
   $insertAt=$total-1
   $ws.Rows.Item("${insertAt}:$($insertAt+$n-$old-1)").Insert(-4121) | Out-Null
  }
 }
 $control=$book.Worksheets.Add($book.Worksheets.Item(1));$control.Name='Controle_Geracao'
 $freight=$book.Worksheets.Add($book.Worksheets.Item(2));$freight.Name='Fretes_Preenchimento'
 $control.Range('A1:D1').Merge();$control.Range('A1').Value(10)=('GERACAO '+$Competencia+' - CONFERENCIA')
 $control.Range('A2:D3').Merge();$control.Range('A2').Value(10)='CONFERENCIA: frete segue formulas historicas do modelo. Cadastros ausentes, despesas de agosto e abrangencia dos impostos aguardam validacao.'
 $control.Range('A2:D3').WrapText=$true
 $control.Range('A5').Value(10)='Competência';$control.Range('B5').Value(10)=$Competencia
 $control.Range('A6').Value(10)='Itens da base';$control.Range('B6').Value(10)=[double]$rows.Count
 $control.Range('A7').Value(10)='NFs da base';$control.Range('B7').Value(10)=[double]$byNF.Count
 $control.Range('A8').Value(10)='NFs com frete a preencher'
 $control.Range('A9').Value(10)='Vínculos externos não atualizados';$control.Range('B9').Value(10)=[double]@($links|Where-Object {$_}).Count
 $control.Range('A10').Value(10)='Januária: custo/kg do modelo';$control.Range('B10').Value(10)=$jaRate
 $control.Range('A11').Value(10)='Regra Januária';$control.Range('B11:D11').Merge();$control.Range('B11').Value(10)='Formula historica do modelo, inclusive vinculos externos de Fev26/Mai26. Validar competencia.'
 $control.Range('A12').Value(10)='Origem do custo Januária';$control.Range('B12:D12').Merge();$control.Range('B12').Value(10)='Valor salvo em FaturamentoJA!AU7 do modelo; conferir competência antes de usar.'
 $control.Range('A13').Value(10)='Fretes recuperados para conferencia';$control.Range('B13').Value(10)=[double]$savedFreights.Count
 $control.Range('A14:D14').Merge();$control.Range('A14').Value(10)='As abas originais foram preservadas. Apenas as três bases de faturamento e o frete aplicado foram atualizados.'
 $control.Range('A15:D15').Merge();$control.Range('A15').Value(10)='CPV, despesas, comissões, Beira Rio e produção são cadastros/fontes do modelo. Não foram extraídos do relatório de faturamento.'
 $control.Range('A16:D16').Merge();$control.Range('A16').Value(10)='Esta geração não comprova o fechamento financeiro. Compare com o original e confira as pendências.'
 $control.Range('A14:D16').WrapText=$true
 $freight.Range('A1:L1').Merge();$freight.Range('A1').Value(10)='FRETES POR NOTA FISCAL'
 $freight.Range('A2:L3').Merge();$freight.Range('A2').Value(10)='No modo padrao, esta aba e um levantamento do frete ausente no relatorio. A coluna I nao substitui o calculo historico. O frete aplicado vem de AU nas abas de faturamento e das fontes auxiliares do modelo.';$freight.Range('A2:L3').WrapText=$true
 $headers=@('Chave NF','Empresa','Unidade','Série','NF','Ano','Peso da base (kg)','Frete original/kg','PREENCHER FRETE FINAL R$/kg','Situação','Itens aguardando frete','Assinatura de identificação/peso')
 $freight.Range('A:L').NumberFormat='@';$freight.Range('G:K').NumberFormat='0.000000'
 $freightRows=[Collections.Generic.List[object]]::new();$indexNF=@{};$rowNF=6;$reused=0;$review=0
 foreach($key in @($byNF.Keys|Sort-Object)){
  $items=$byNF[$key];$r=$items[0];$weight=0.0;$pending=0;$rates=@{}
  $parts=@();foreach($i in $items){$weight+=Num $i.peso;$rate=Num $i.frete_kg;if($null -ne $rate){$rates[$rate.ToString('R',$culture)]=$true};if($i.unidade_documento -ne '102' -and ((Num $i.frete)-eq 1) -and ($null -eq $rate -or $rate -eq 0)){$pending++};$parts+="$(ItemKey $i.unidade_documento $i.serie $i.nota_numero $i.produto $i.cliente $i.pedido $i.cfop $i.data (Num $i.peso))|$($i.frete)"}
  $sha=[Security.Cryptography.SHA256]::Create();$sig=([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes((@($parts|Sort-Object)-join "`n"))))).Replace('-','').ToLowerInvariant();$sha.Dispose()
  $manual=$null
  if($savedFreights.ContainsKey($key)){if($savedFreights[$key][1] -eq $sig){$manual=$savedFreights[$key][0];$reused++}else{$review++}}
  $original=if($rates.Count -eq 1){Num @($rates.Keys)[0]}else{'Varia por item'}
  $freightRows.Add(@($key,(SafeText $r.empresa_contexto),(SafeText $r.unidade_documento),(SafeText $r.serie),(SafeText $r.nota_numero),$r.data.Substring(0,4),$weight,$original,$manual,$null,[double]$pending,$sig))
  $indexNF[$key]=$rowNF;$rowNF++
 }
 $work=Join-Path $homeOut "trabalho_$stamp";New-Item -ItemType Directory -Force -Path $work|Out-Null
 $freightCSV=Join-Path $work 'Fretes.csv'
 $freightRows|ForEach-Object{
  $o=[ordered]@{};for($i=0;$i -lt 12;$i++){$v=$_[$i];if($v -is [double]){$v=$v.ToString('R',$culture)};$o[$headers[$i]]=$v};[pscustomobject]$o
 }|Export-Csv -NoTypeInformation -LiteralPath $freightCSV -Delimiter ';' -Encoding UTF8
 $fq=$freight.QueryTables.Add("TEXT;$freightCSV",$freight.Range('A5'));$fq.TextFileParseType=1;$fq.TextFileStartRow=1;$fq.TextFilePlatform=65001;$fq.TextFileSemicolonDelimiter=$true;$fq.TextFileCommaDelimiter=$false;$fq.TextFileTextQualifier=1
 $fq.TextFileDecimalSeparator='.';$fq.TextFileThousandsSeparator=',';$fq.TextFileColumnDataTypes=[object[]]@(2,2,2,2,2,2,1,1,1,2,1,2);$fq.FieldNames=$true;$fq.AdjustColumnWidth=$false;$fq.RefreshStyle=0;$fq.Refresh($false)|Out-Null;$fq.Delete()
 $lastNF=$rowNF-1
 $freight.Range("J6:J$lastNF").NumberFormat='0'
 $freight.Range("J6:J$lastNF").FormulaR1C1='=IF(RC[-7]="102","Januária mensal",IF(RC[-1]<>"","Preenchido",IF(RC[1]>0,"PENDENTE","Original disponível")))'
 $control.Range('B8').Formula="=COUNTIF(Fretes_Preenchimento!J6:J$lastNF,""PENDENTE"")"
 $control.Range('B13').Value(10)=[double]$reused
 $control.Range('A17').Value(10)='Fretes anteriores exigindo revisão';$control.Range('B17').Value(10)=[double]$review
 $freight.Range("I6:I$lastNF").Interior.Color=10092543
 $freight.Range("I6:I$lastNF").NumberFormat='0.0000000000'
 $freight.Range("G6:G$lastNF").NumberFormatLocal='#.##0,00'
 $freight.Range("H6:I$lastNF").NumberFormatLocal='0,0000000000'
 $freight.Range("I6:I$lastNF").Validation.Add(2,1,7,'0','100000')
 $freight.Range("A5:L$lastNF").AutoFilter() | Out-Null
 $freight.Columns.Item('A').Hidden=$true;$freight.Columns.Item('L').Hidden=$true;$freight.Columns.Item('K').NumberFormat='0'
 $audit=@();$unmatchedTotal=0
 foreach($name in $groups){
  Log "Atualizando $name ($($data[$name].Count) itens)."
  $ws=$book.Worksheets.Item($name);$old=$olds[$name];$width=$widths[$name];$capacity=$caps[$name];$n=$data[$name].Count
  $lookup=@{};$prototype=$null
  for($offset=0;$offset -lt $capacity;$offset+=250){
   $size=[math]::Min(250,$capacity-$offset);$a=$offset+7;$b=$a+$size-1
   $block=$ws.Range("A${a}:$(Col $width)$b").FormulaR1C1
   for($i=1;$i -le $size;$i++){
    if($null -eq $block[$i,4] -or $null -eq $block[$i,24] -or "$($block[$i,24])" -eq ''){continue}
    $date=[datetime]::FromOADate([double]($block[$i,4])).ToString('yyyy-MM-dd')
    $k=ItemKey $block[$i,7] $block[$i,8] $block[$i,9] $block[$i,24] $block[$i,15] $block[$i,10] $block[$i,28] $date $block[$i,31]
    $cells=New-Object 'object[]' ($width-45);$cells[0]=$block[$i,1]
    for($col=47;$col -le $width;$col++){$cells[$col-46]=$block[$i,$col]}
    if($null -eq $prototype){$prototype=$cells}
    if($lookup.ContainsKey($k)){$lookup[$k]=$null}else{$lookup[$k]=$cells}
   }
   $block=$null
  }
  $ws.Range("A7:$(Col $width)$($capacity+6)").ClearContents() | Out-Null
  $ws.Range("H7:I$($capacity+6)").NumberFormat='@'
  # Importação nativa evita a coerção de tipos do adaptador COM em matrizes
  # heterogêneas. A conexão temporária é removida após carregar os valores.
  $work=Join-Path $homeOut "trabalho_$stamp";New-Item -ItemType Directory -Force -Path $work|Out-Null
  $importFile=Join-Path $work "$name.csv"
  $data[$name]|Select-Object -Property $fields|Export-Csv -LiteralPath $importFile -Delimiter ';' -NoTypeInformation -Encoding UTF8
  $oldHeaders=$ws.Range('B6:AT6').Value2
  $q=$ws.QueryTables.Add("TEXT;$importFile",$ws.Range('B6'))
  $q.TextFileParseType=1;$q.TextFileSemicolonDelimiter=$true;$q.TextFileCommaDelimiter=$false;$q.TextFileTabDelimiter=$false;$q.TextFileTextQualifier=1;$q.TextFilePlatform=65001;$q.TextFileStartRow=1
  $types=@();foreach($field in $fields){$types+=if($field -eq 'data'){5}elseif($field -in $numeric){1}else{2}}
  $q.TextFileDecimalSeparator='.';$q.TextFileThousandsSeparator=','
  $q.TextFileColumnDataTypes=[object[]]$types;$q.FieldNames=$true;$q.PreserveFormatting=$true;$q.AdjustColumnWidth=$false;$q.RefreshStyle=0
  $q.Refresh($false)|Out-Null;$q.Delete()
  for($hc=1;$hc -le 45;$hc++){$ws.Cells.Item(6,$hc+1).Value(10)=[string]$oldHeaders[1,$hc]}
  $unmatched=0;$resolved=[Collections.Generic.List[object]]::new()
  for($j=0;$j -lt $n;$j++){
    $r=$data[$name][$j]
    $k=ItemKey $r.unidade_documento $r.serie $r.nota_numero $r.produto $r.cliente $r.pedido $r.cfop $r.data (Num $r.peso)
    $matched=$lookup.ContainsKey($k) -and $null -ne $lookup[$k]
    $cells=$prototype;if($matched){$cells=$lookup[$k]}else{$unmatched++}
    $resolved.Add(@{cells=$cells;matched=$matched})
  }
  # Fórmulas iguais são atribuídas por grupos de intervalos nativos, sem
  # transmitir matrizes grandes de fórmulas ao adaptador COM.
  foreach($c in @(1)+@(47..$width)){
   $buckets=@{}
   for($j=0;$j -lt $n;$j++){
    $at=if($c -eq 1){0}else{$c-46};$v=$resolved[$j].cells[$at]
    if($null -eq $v -or "$v" -eq ''){continue}
    if(!$resolved[$j].matched -and $v -is [double] -and $v -ne 0){$v='=NA()'}
    # O CSV conserva os códigos como texto. O modelo possui também códigos
    # inteiros no CondPagamento (ex.: 1421). Converte apenas a representação
    # canônica, sem remover zeros à esquerda nem inventar prazo de pagamento.
    if($v -is [string] -and $v -match '^=VLOOKUP\(([^,]+),CondPagamento!'){
     $arg=$Matches[1];$norm='IF(AND(ISNUMBER(IFERROR(--'+$arg+',"")),'+$arg+'=TEXT(IFERROR(--'+$arg+',0),"0")),--'+$arg+','+$arg+')'
     $v=[regex]::Replace($v,'^=VLOOKUP\([^,]+,CondPagamento!',('=VLOOKUP('+$norm+',CondPagamento!'))
    }
    $key=$v.GetType().Name+':'+"$v"
    if(!$buckets.ContainsKey($key)){$buckets[$key]=@{value=$v;indices=[Collections.Generic.List[int]]::new()}}
    $buckets[$key].indices.Add($j+7)
   }
   foreach($bucket in $buckets.Values){WriteGroup $ws (Col $c) $bucket.indices $bucket.value}
   if($c%15 -eq 0){Log "${name}: fórmulas até $(Col $c)."}
  }
  # Constantes manuais pertencem ao item correspondente, nunca ao prototipo.
  # Restauracao individual e leitura de retorno evitam perdas silenciosas no COM.
  $constantesConferidas=0
  for($j=0;$j -lt $n;$j++){
   if(!$resolved[$j].matched){continue}
   foreach($c in @(48..$width)){
    $v=$resolved[$j].cells[$c-46]
    if($null -eq $v -or "$v" -eq '' -or ($v -is [string] -and $v.StartsWith('='))){continue}
    if($v -is [double] -and $v -eq 0){continue}
    $cell=$ws.Cells.Item($j+7,$c)
    if($v -is [string]){$cell.Value(10)=[string]$v}else{$cell.Value(10)=[double]$v}
    $actual=$cell.Value2
    if("$actual" -ne "$v"){throw "Constante nao preservada: $name!$(Col $c)$($j+7)"}
    $constantesConferidas++
   }
  }
  Log "$name : $constantesConferidas constantes do modelo restauradas e conferidas."
  $helper=$width+1;$helperCol=Col $helper
  $keyFile=Join-Path $work "$name-chaves.csv"
  $data[$name]|ForEach-Object{[pscustomobject]@{chave_nf=(NF $_)}}|Export-Csv -NoTypeInformation -LiteralPath $keyFile -Delimiter ';' -Encoding UTF8
  $kq=$ws.QueryTables.Add("TEXT;$keyFile",$ws.Cells.Item(6,$helper));$kq.TextFileParseType=1;$kq.TextFileStartRow=1;$kq.TextFilePlatform=65001;$kq.TextFileColumnDataTypes=[object[]]@(2);$kq.FieldNames=$true;$kq.AdjustColumnWidth=$false;$kq.RefreshStyle=0;$kq.Refresh($false)|Out-Null;$kq.Delete()
  $ws.Cells.Item(6,$helper).Value(10)='Chave NF para frete';$ws.Columns.Item($helper).Hidden=$true
  if($FreteSimplificado){
  if($name -eq 'FaturamentoJA'){$ws.Range("AU7:AU$($n+6)").FormulaR1C1='=IF(RC14>1,0,IF(RC14=1,Controle_Geracao!R10C2,NA()))'}
  else{
   $manual="INDEX(Fretes_Preenchimento!R6C9:R${lastNF}C9,MATCH(RC${helper},Fretes_Preenchimento!R6C1:R${lastNF}C1,0))"
   $ws.Range("AU7:AU$($n+6)").FormulaR1C1="=IF(COUNTBLANK($manual)=0,$manual,IF(OR(AND(RC14=1,OR(RC40="""",RC40=0)),RC40<0),0,RC40))"
  }
  }
  $ws.Range('C5').Value(10)=($inicioMes.ToString('dd/MM')+' a '+$fimMes.ToString('dd/MM'));$ws.Range('D5').Value(10)=$fimMes.ToOADate()
  $audit+=@{aba=$name;itens=$n;linhas_sem_correspondencia_unica_no_modelo=$unmatched;capacidade=$capacity}
  $unmatchedTotal+=$unmatched
 }
 $control.Range('A18').Value(10)='Itens usando fórmula padrão do modelo';$control.Range('B18').Value(10)=[double]$unmatchedTotal
 $control.Range('A19:D20').Merge();$control.Range('A19').Value(10)='Itens sem correspondência única no modelo usam fórmulas padrão, sem copiar valores financeiros manuais de outra linha. Confira esses itens antes do fechamento.';$control.Range('A19:D20').WrapText=$true
 foreach($ws in @($control,$freight)){
  $ws.Range('A1:L1').Interior.Color=2692990;$ws.Range('A1:L1').Font.Color=16777215;$ws.Range('A1:L1').Font.Bold=$true;$ws.Range('A1:L1').Font.Size=14;$ws.Rows.Item(1).RowHeight=28
  $ws.Rows.Item('2:3').RowHeight=24;$ws.Cells.Font.Name='Calibri';$ws.Columns.Item('B:F').ColumnWidth=15
 }
 $control.Columns.Item('A').ColumnWidth=43;$control.Columns.Item('B:D').ColumnWidth=25;$control.Rows.Item('14:20').RowHeight=24
 $control.Range('B6:B8').NumberFormatLocal='#.##0';$control.Range('B10').NumberFormatLocal='0,0000000000'
 $freight.Range('A5:L5').Interior.Color=2692990;$freight.Range('A5:L5').Font.Color=16777215;$freight.Range('A5:L5').Font.Bold=$true;$freight.Range('A5:L5').WrapText=$true;$freight.Rows.Item(5).RowHeight=34;$freight.Columns.Item('G:K').ColumnWidth=25;$freight.Columns.Item('J').ColumnWidth=25
 if($previaNovembro){
  $control.Range('A2').Value(10)='PREVIA NOVEMBRO: faturamento do CSV. Frete do relatorio ou coluna I. Custos e cadastros de outubro nao homologados para novembro; resultados financeiros pendentes.'
  $control.Range('B10').Formula='=NA()'
  $control.Range('B11').Value(10)='Januaria: custo mensal de novembro pendente. Tipos maiores que 1: zero.'
  $control.Range('B12').Value(10)='Nenhum custo mensal de outubro aplicado a novembro.'
  $freight.Range('A2').Value(10)='Coluna I: frete FINAL em R$/kg da NF, nao o total. Em branco usa frete valido do CSV; ausente permanece pendente. Januaria aguarda custo mensal.'
  foreach($name in $groups){
   $ws=$book.Worksheets.Item($name);$last=$data[$name].Count+6
   $lastCost=switch($name){'FaturamentoANeRA'{'BA'}'FaturamentoRN'{'BB'}'FaturamentoJA'{'AY'}}
   if($last -ge 7){$ws.Range("AV7:${lastCost}$last").Formula='=NA()'}
   if($name -ne 'FaturamentoJA'){
    $formula=[string]$ws.Range('AU7').FormulaR1C1
    $formula=$formula.Replace('),0,RC40))','),NA(),RC40))')
    $ws.Range("AU7:AU$last").FormulaR1C1=$formula
   }
  }
  $mix=$book.Worksheets.Item('AnaliseMixPMInclusiveCDs')
  foreach($rr in @(4..109)+@(113..116)){$mix.Cells.Item($rr,5).Formula='=NA()';$mix.Cells.Item($rr,7).Formula='=NA()'}
  $mix.Range('D134:D137').Formula='=NA()'
 }

 if($ModoPreenchimento){
  function NovaEntrada($nome,$headers,$records,$types){
   $sheet=$book.Worksheets.Add([Type]::Missing,$book.Worksheets.Item($book.Worksheets.Count));$sheet.Name=$nome
   $file=Join-Path $work ($nome+'.csv')
   $records|Export-Csv -NoTypeInformation -LiteralPath $file -Delimiter ';' -Encoding UTF8
   $qt=$sheet.QueryTables.Add("TEXT;$file",$sheet.Range('A5'))
   $qt.TextFileParseType=1;$qt.TextFileStartRow=1;$qt.TextFilePlatform=65001;$qt.TextFileSemicolonDelimiter=$true;$qt.TextFileCommaDelimiter=$false;$qt.TextFileTextQualifier=1
   $qt.TextFileDecimalSeparator='.';$qt.TextFileThousandsSeparator=',';$qt.TextFileColumnDataTypes=[object[]]$types;$qt.FieldNames=$true;$qt.AdjustColumnWidth=$false;$qt.RefreshStyle=0;$qt.Refresh($false)|Out-Null;$qt.Delete()
   $sheet.Range('A1:V1').Merge();$sheet.Range('A1').Value(10)=$nome
   $sheet.Range('A2:V3').Merge();$sheet.Range('A2').Value(10)='AMARELO: entrada para preencher ou corrigir. Vazio significa pendente; zero deve ser confirmado. As formulas das abas de resultado usam estas entradas. Identificadores e dados do relatorio nao sao despesas.'
   $sheet.Range('A2:V3').WrapText=$true;$sheet.Rows.Item('2:3').RowHeight=27
   $sheet.Range('A1:V1').Interior.Color=2692990;$sheet.Range('A1:V1').Font.Color=16777215;$sheet.Range('A1:V1').Font.Bold=$true
   $sheet.Range('A5:V5').Interior.Color=2692990;$sheet.Range('A5:V5').Font.Color=16777215;$sheet.Range('A5:V5').Font.Bold=$true;$sheet.Rows.Item(5).RowHeight=42;$sheet.Range('A5:V5').WrapText=$true
   $sheet.Cells.Font.Name='Calibri';$sheet.Cells.Font.Size=11;$sheet.Columns.Item('A:V').ColumnWidth=18
   $last=$records.Count+5;if($last -ge 6){$sheet.Range("A5:$(Col $headers.Count)$last").AutoFilter()|Out-Null}
   return $sheet
  }
  $records=[Collections.Generic.List[object]]::new();$starts=@{};$cursor=6
  $headers=@('Empresa','Unidade','Serie','NF','Produto','Cliente','Vendedor','Peso kg','Preco praticado','Comissao R$/kg','Adicional comissao R$/kg','Contrato R$/kg','Contrato administrativo R$/kg','Logistica reversa R$/kg','Pallet R$/kg','Descarga R$/kg','Canal venda','Vendedor pai','Condicao pagamento NF','Rota cliente','Rota pedido','Regiao cidade')
  foreach($name in $groups){
   $starts[$name]=$cursor
   foreach($r in $data[$name]){
    $values=@($r.empresa_contexto,$r.unidade_documento,$r.serie,$r.nota_numero,$r.produto,$r.cliente,$r.vendedor,$r.peso,$r.preco_praticado,$null,$null,$null,$null,$null,$null,$null,$null,$null,$r.cond_pag_nota,$r.rota_cliente,$r.rota_pedido,$null)
    $o=[ordered]@{};for($i=0;$i -lt $headers.Count;$i++){$o[$headers[$i]]=if($null -eq $values[$i]){$null}else{SafeText $values[$i]}}
    $records.Add([pscustomobject]$o);$cursor++
   }
  }
  $types=@(2,2,2,2,2,2,2,1,1,1,1,1,1,1,1,1,2,2,2,2,2,2)
  $inputSheet=NovaEntrada 'Preencher_Itens' $headers $records $types
  $lastInput=$records.Count+5;$inputSheet.Range("J6:V$lastInput").Interior.Color=10092543;$inputSheet.Range("J6:P$lastInput").NumberFormat='0.000000'
  $inputSheet.Range('J2').AddComment('Comissao e despesas: valores finais por kg, segundo a apuracao responsavel. Nao digitar salario ou percentual nestas colunas. Canal, vendedor pai, condicao, rotas e regiao sao ajustes cadastrais opcionais; vazios conservam o cadastro/formula existente.')|Out-Null
  foreach($name in $groups){
   $ws=$book.Worksheets.Item($name);$last=$data[$name].Count+6;$delta=$starts[$name]-7
   if($last -lt 7){continue}
   $map=switch($name){
    'FaturamentoANeRA'{@{AV=10;AW=11;AX=12;AY=14;AZ=15;BA=16}}
    'FaturamentoRN'{@{AV=10;AW=11;AX=12;AY=13;AZ=14;BA=15;BB=16}}
    'FaturamentoJA'{@{AV=10;AW=11;AX=14;AY=16}}
   }
   foreach($c in $map.Keys){$ic=$map[$c];$ref="Preencher_Itens!R[$delta]C$ic";$ws.Range("${c}7:${c}$last").FormulaR1C1="=IF(COUNTBLANK($ref)>0,NA(),$ref)"}
   # Optional cadastral overrides keep each existing formula as fallback.
   $overrides=switch($name){'FaturamentoANeRA'{@{BC=17;BO=18;CX=22}}'FaturamentoRN'{@{BD=17;BP=18}}default{@{}}}
   foreach($c in $overrides.Keys){
    $colIndex=0;foreach($ch in $c.ToCharArray()){$colIndex=$colIndex*26+[int]$ch-64}
    $buckets=@{}
    for($j=0;$j -lt $n;$j++){
     $f=[string]$resolved[$j].cells[$colIndex-46];$ref="Preencher_Itens!R[$delta]C$($overrides[$c])"
     $fallback=if($f.StartsWith('=')){$f.Substring(1)}elseif($f){'"'+$f.Replace('"','""')+'"'}else{'""'}
     $formula="=IF(COUNTBLANK($ref)=0,$ref,$fallback)"
     if(!$buckets.ContainsKey($formula)){$buckets[$formula]=[Collections.Generic.List[int]]::new()}
     $buckets[$formula].Add($j+7)
    }
    foreach($formula in $buckets.Keys){WriteGroup $ws $c $buckets[$formula] $formula}
   }
   foreach($pair in @(@('AT',19),@('S',20),@('T',21))){$ref="Preencher_Itens!R[$delta]C$($pair[1])";$c=$pair[0];$ws.Range("${c}7:${c}$last").FormulaR1C1="=IF(COUNTBLANK($ref)>0,"""",$ref)"}
  }
  # CPV is a monthly input per product; output formulas stay on the original Mix tab.
  $mix=$book.Worksheets.Item('AnaliseMixPMInclusiveCDs');$cpvRows=[Collections.Generic.List[object]]::new();$productRows=@(4..109)+@(113..116)
  foreach($rr in $productRows){$cpvRows.Add([pscustomobject][ordered]@{Produto=$mix.Cells.Item($rr,2).Value2;Descricao=$mix.Cells.Item($rr,3).Value2;Competencia=$Competencia;'CPV R$/kg'=$null})}
  $cpv=NovaEntrada 'Preencher_CPV' @('Produto','Descricao','Competencia','CPV R$/kg') $cpvRows @(2,2,2,1)
  $cpv.Range("D6:D$($cpvRows.Count+5)").Interior.Color=10092543;$cpv.Range("D6:D$($cpvRows.Count+5)").NumberFormat='0.000000'
  $pos=6
  foreach($rr in $productRows){
   $mix.Cells.Item($rr,5).Formula="=IF(COUNTBLANK(Preencher_CPV!D$pos)>0,NA(),Preencher_CPV!D$pos)"
   $mix.Cells.Item($rr,7).Formula="=IF(D$rr=0,0,H$rr/SUM(`$H`$4:`$H`$109,`$H`$113:`$H`$116)*`$D`$139/D$rr)"
   $pos++
  }
  $monthlyRows=[Collections.Generic.List[object]]::new()
  foreach($entry in @(@('Despesa administrativa','R$'),@('Despesa financeira','R$'),@('Despesa comercial sem comissao','R$'),@('Despesa logistica','R$'),@('Custo mensal frete Januaria','R$/kg'))){$monthlyRows.Add([pscustomobject][ordered]@{Competencia=$Competencia;Entrada=$entry[0];Unidade=$entry[1];Valor=$null})}
  $monthly=NovaEntrada 'Preencher_Mensal' @('Competencia','Entrada','Unidade','Valor') $monthlyRows @(2,2,2,1)
  $monthly.Range('D6:D10').Interior.Color=10092543;$monthly.Range('D6:D10').NumberFormat='0.000000'
  for($rr=134;$rr -le 137;$rr++){$ir=$rr-128;$mix.Cells.Item($rr,4).Formula="=IF(COUNTBLANK(Preencher_Mensal!D$ir)>0,NA(),Preencher_Mensal!D$ir)"}
  $oldD139=[string]$mix.Range('D139').Formula;$mix.Range('D139').Formula=('=IF(COUNTBLANK(Preencher_Mensal!D6:D9)>0,NA(),'+$oldD139.Substring(1)+')')
  $control.Range('B10').Formula='=IF(COUNTBLANK(Preencher_Mensal!D10)>0,NA(),Preencher_Mensal!D10)'
  $control.Range('A2').Value(10)='PREENCHIMENTO: complete as celulas amarelas. Fretes por NF; custos e ajustes cadastrais por item; CPV por produto; despesas mensais. Os valores antigos das abas auxiliares sao referencias, nao custos confirmados deste periodo.'
  $control.Range('A15').Value(10)='Cadastros opcionais em Preencher_Itens: canal, vendedor pai, condicao, rotas e regiao. Valores em branco conservam a origem/cadastro existente. Custos vazios permanecem pendentes; zero deve ser confirmado.'
 }
 Log 'Recalculando a cópia no Excel, sem atualizar vínculos externos.'
 if(!$FreteSimplificado){
  $mix=$book.Worksheets.Item('AnaliseMixPMInclusiveCDs')
  foreach($rr in @(4..109)+@(113..116)){
   $f=[string]$mix.Cells.Item($rr,7).Formula
   if($f.StartsWith('=IFERROR(') -and $f.EndsWith(',0)')){
    $expr=$f.Substring(9,$f.Length-12)
    $mix.Cells.Item($rr,7).Formula=('=IF(D'+$rr+'=0,0,'+$expr+')')
   }
  }
 }
 $excel.CalculateFull()
 # O arquivo entregue deve atualizar os resultados ao preencher o frete.
 $excel.Calculation=-4105
 for($ci=$book.Connections.Count;$ci -ge 1;$ci--){$connection=$book.Connections.Item($ci);if($connection.Name -notin $connectionsBefore){$connection.Delete()}}
 $pivots=@();$originalCaches=@();foreach($pc in $book.PivotCaches()){$originalCaches+=,$pc}
 foreach($pc in $originalCaches){
  if($pc.SourceType -ne 1){$pivots+=@{status='fonte_externa_preservada'};continue}
  $pd="$($pc.SourceData)";$oldIndex=$pc.Index;$newCache=$null
  foreach($pn in $groups){if($pd.Contains($pn) -and $pd -match 'C(\d+)$'){
    $pw=[int]$Matches[1];$ps=$book.Worksheets.Item($pn);$pr=$ps.Range($ps.Cells.Item(6,2),$ps.Cells.Item($data[$pn].Count+6,$pw))
    $newCache=$book.PivotCaches().Create(1,$pr.Address($true,$true,-4150,$true))
    if(!("$($newCache.SourceData)".Contains($pn))){throw 'Origem da tabela dinâmica não conferiu.'}
  }}
  if($newCache){
   $pivotFailure=$false
   foreach($pivotSheet in $book.Worksheets){
    $affected=@();foreach($pt in $pivotSheet.PivotTables()){if($pt.CacheIndex -eq $oldIndex){$affected+=,$pt}}
    foreach($pt in $affected){
     try{
      if($previaNovembro){$pt.ClearAllFilters()}
      $pt.ChangePivotCache($newCache);$pt.RefreshTable()|Out-Null
     }catch{
      if(!$previaNovembro){throw}
      $pivotFailure=$true;$pivotName=[string]$pt.Name
      $pt.ClearTable()
      $control.Range('A16').Value(10)='PREVIA: tabela dinamica incompativel removida para nao exibir outubro. Conferir recibo JSON. Custos de novembro pendentes.'
      $pivots+=@{status='PENDENTE_RECONSTRUCAO';aba=$pivotSheet.Name;nome=$pivotName;acao='Tabela antiga limpa; sem numeros de outubro'}
      Log "Tabela dinamica $pivotName nao atualizada; conteudo antigo removido da previa."
     }
    }
   }
   if(!$pivotFailure){$pivots+=@{status='atualizado';fonte="$($newCache.SourceData)"}}
  }else{$pc.Refresh();$pivots+=@{status='atualizado';fonte="$($pc.SourceData)"}}
 }
 $excel.CalculateFull()
 $control.Activate();$excel.ActiveWindow.ScrollRow=1;$excel.ActiveWindow.ScrollColumn=1
 $control.Range('A14:D16').RowHeight=32
 $control.Range('B11:D12').WrapText=$true;$control.Rows.Item('11:12').RowHeight=32
 $freight.Activate();$freight.Range('B6').Select();$excel.ActiveWindow.FreezePanes=$true;$control.Activate()
 $qa=Join-Path $homeOut 'verificacao';New-Item -ItemType Directory -Force -Path $qa|Out-Null
 $control.PageSetup.PrintArea='$A$1:$D$20';$control.PageSetup.Zoom=$false;$control.PageSetup.FitToPagesWide=1;$control.PageSetup.FitToPagesTall=1
 $control.ExportAsFixedFormat(0,(Join-Path $qa 'Controle.pdf'))
 if($ModoPreenchimento){$control.PageSetup.PrintArea='$A$1:$D$20'}
 $book.Save()
 $pending=$control.Range('B8').Value2
 $report=@{arquivo=$output;competencia=$Competencia;itens=$rows.Count;nfs=$byNF.Count;nfs_frete_pendente=$pending;abas_originais=$sheetsBefore;abas_adicionadas=@('Controle_Geracao','Fretes_Preenchimento');bases=$audit;vinculos_nao_atualizados=$links;fretes_reusados=$reused;fretes_revisar=$review;pivots=$pivots;modelo_sha256=$modelHash;base_sha256=(SharedHash $Base);financeiro='PROVISORIO_PARA_CONFERENCIA';cadastros_novembro_pendentes=[bool]$previaNovembro;metodo_frete=$(if($FreteSimplificado){'SIMPLIFICADO'}else{'FORMULAS_MODELO'});modo_preenchimento=[bool]$ModoPreenchimento;periodo_inicio=$inicioMes.ToString('yyyy-MM-dd');periodo_fim=$fimMes.ToString('yyyy-MM-dd');script_sha256=(SharedHash $PSCommandPath);pendencias_financeiras=@('Despesas!102;1278;MG sem custo comprovado','Despesas externas Ago26 mantidas do modelo','Januaria: vinculos mensais historicos mantidos','Impostos: abrangencia original a homologar','Origem ERP de desc_finan a conferir')}
 $report|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $homeOut "conferencia_${stamp}.json") -Encoding UTF8
 $completed=$true
 Log "Concluído: $output. NFs aguardando frete: $pending."
}catch{
 Log "Falha: $($_.Exception.Message). Originais preservados; a saída não está validada."
 throw
}finally{
 if($previous){try{$previous.Close($false)}catch{}}
 if($book){try{$book.Close($false)}catch{}}
 if($excel){try{$excel.Quit()}catch{};try{[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($excel)}catch{}}
 if(!$completed -and (Test-Path -LiteralPath $output)){
  $failed=Join-Path $homeOut 'incompletas';New-Item -ItemType Directory -Force -Path $failed|Out-Null
  Move-Item -LiteralPath $output -Destination (Join-Path $failed ([IO.Path]::GetFileName($output)))
 }
 if((SharedHash $Modelo) -ne $modelHash){throw 'O modelo mudou durante a execução. Não utilizar a saída sem conferir.'}
}
