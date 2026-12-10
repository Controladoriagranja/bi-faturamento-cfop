"""Calendario seg-sex; referencia nacional e feriados locais explicitamente cadastrados."""
from calendar import monthrange
from datetime import date,timedelta

SOURCE='https://agenciagov.ebc.com.br/noticias/202512/confira-o-calendario-oficial-de-feriados-nacionais-e-pontos-facultativos-em-2026'


def holidays(year):
    # Pascoa gregoriana; a sexta-feira anterior e referencia a conferir na empresa.
    a=year%19;b=year//100;c=year%100;d=b//4;e=b%4;f=(b+8)//25;g=(b-f+1)//3
    h=(19*a+b-d-g+15)%30;i=c//4;k=c%4;l=(32+2*e+2*i-h-k)%7;m=(a+11*h+22*l)//451
    easter=date(year,(h+l-7*m+114)//31,(h+l-7*m+114)%31+1)
    return {date(year,mo,da) for mo,da in [(1,1),(4,21),(5,1),(9,7),(10,12),(11,2),(11,15),(11,20),(12,25)]}|{easter-timedelta(days=2)}


def calendar_counts(year,month,extra=''):
    days=[date(year,month,d) for d in range(1,monthrange(year,month)[1]+1)]
    local=set()
    for text in str(extra or '').replace(';',',').replace('\n',',').split(','):
        if not text.strip():continue
        value=date.fromisoformat(text.strip())
        if (value.year,value.month)!=(year,month):raise ValueError('Feriado local fora da competencia.')
        local.add(value)
    festive=holidays(year)|local
    return dict(dias_uteis=sum(d.weekday()<5 and d not in festive for d in days),
                domingos_feriados=sum(d.weekday()==6 or d in festive for d in days),
                sabados=sum(d.weekday()==5 for d in days),domingos=sum(d.weekday()==6 for d in days),
                dias_mes=len(days),feriados=[str(d) for d in days if d in festive],
                origem='Segunda a sexta; referencia nacional + feriados locais cadastrados',fonte=SOURCE,
                conferir_feriados_locais=True)
