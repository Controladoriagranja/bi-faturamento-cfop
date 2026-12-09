"""Verificações pequenas com dados sintéticos, sem banco ou Excel."""
import unittest
from copy import deepcopy
from datetime import date
from geracao_local.regras import DEFAULT,tratar

def item(id,cfop='5101-01',**changes):
    x=dict(id=id,data=date(2026,11,4),empresa_contexto='1',unidade_documento='111',serie='001',nota_numero=str(id),produto='00349',cliente='00123',pedido='0987',valor_total_faturado='100.00',peso='10',cfop=cfop,cfop_descricao='VENDA',cond_pag_nota='ATO')
    x.update(changes);return x

class RegrasTest(unittest.TestCase):
    def test_copia_antes_de_excluir_venda(self):
        venda=item(1,'6119-22',cond_pag_nota='28BC');remessa=item(2,'6924-07')
        out,excluded,links,s=tratar([venda,remessa],[venda],DEFAULT)
        self.assertEqual([r['id'] for r in out],[2]);self.assertEqual(out[0]['cond_pag_nota'],'28BC')
        self.assertEqual(s['condicoes_copiadas'],1);self.assertEqual(len(excluded),1)
    def test_exclusao_antes_do_vinculo(self):
        venda=item(1,'5118-01',cfop_descricao='BONIFICAÇÃO',cond_pag_nota='28BC');remessa=item(2,'5923-01')
        out,_,links,_=tratar([venda,remessa],[venda],DEFAULT)
        self.assertEqual(out[0]['cond_pag_nota'],'ATO');self.assertEqual(links[0]['status'],'SEM_VENDA')
    def test_ambiguidade_nao_escolhe_primeira(self):
        donors=[item(1,'5122-01'),item(2,'6122-02')];out,_,links,_=tratar([item(3,'5923-01')],donors,DEFAULT)
        self.assertEqual(links[0]['status'],'AMBIGUO');self.assertEqual(out[0]['cond_pag_nota'],'ATO')
    def test_vigencia_e_regras_editadas(self):
        x=item(1,'5949-30');out,_,_,_=tratar([x],[],DEFAULT);self.assertEqual(out,[])
        c=deepcopy(DEFAULT);c['excecoes']=[];out,_,_,_=tratar([x],[],c);self.assertEqual(len(out),1)
    def test_zeros_preservados(self):
        out,_,_,_=tratar([item(1)],[],DEFAULT)
        self.assertEqual(out[0]['serie'],'001');self.assertEqual(out[0]['produto'],'00349')
    def test_sem_par_exclui_venda(self):
        out,_,_,s=tratar([item(1,'5118-01')],[],DEFAULT)
        self.assertEqual(out,[]);self.assertEqual(s['excluidas'],1)

if __name__=='__main__':unittest.main()
