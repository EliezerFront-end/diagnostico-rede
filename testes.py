# Testes do programa. Rode com: python -m unittest testes.py
import unittest
from datetime import datetime
from unittest.mock import patch
import diagnostico as d


class TestDiagnostico(unittest.TestCase):
    def test_para_na_primeira_falha(self):
        for posicao, etapa in enumerate(d.ORDEM):
            resultados, falha = d.diagnosticar(etapa)
            self.assertEqual(falha, etapa)
            self.assertEqual(len(resultados), posicao + 1)

    def test_tudo_certo(self):
        with patch.dict(d.TESTES, {e: lambda: (True, None) for e in d.ORDEM}):
            resultados, falha = d.diagnosticar()
        self.assertIsNone(falha)
        self.assertEqual(len(resultados), 5)

    def test_endereco_sem_dhcp(self):
        with patch.object(d, "descobrir_ip", return_value="169.254.10.20"):
            self.assertFalse(d.testar_ip()[0])
        with patch.object(d, "descobrir_ip", return_value="192.168.0.15"):
            self.assertTrue(d.testar_ip()[0])

    def test_gateway_windows_e_linux(self):
        janela = "          0.0.0.0          0.0.0.0      192.168.0.1     192.168.0.15     25\n"
        self.assertEqual(d.achar_gateway(janela, True), "192.168.0.1")
        self.assertEqual(d.achar_gateway("default via 10.0.0.1 dev eth0", False), "10.0.0.1")
        self.assertIsNone(d.achar_gateway("", True))

    def test_roteador_que_bloqueia_ping(self):
        respostas = {"192.168.0.1": (False, None), "8.8.8.8": (True, 12.0)}
        with patch.object(d, "achar_gateway", return_value="192.168.0.1"), \
                patch.object(d, "rodar", return_value=(0, "")), \
                patch.object(d, "ping", side_effect=respostas.get):
            self.assertTrue(d.testar_gateway()[0])

    def test_ping_do_windows(self):
        bom = "Resposta de 8.8.8.8: bytes=32 tempo=14ms TTL=117"
        ruim = "Resposta de 192.168.0.15: Host de destino inacessível."
        with patch.object(d, "rodar", return_value=(0, bom)):
            self.assertEqual(d.ping("8.8.8.8"), (True, 14.0))
        with patch.object(d, "rodar", return_value=(0, ruim)):
            self.assertFalse(d.ping("8.8.8.8")[0])

    def test_chamado_nao_mostra_ip(self):
        resultados, falha = d.diagnosticar("dns")
        texto = d.escrever_chamado(resultados, falha, datetime(2026, 12, 28, 12, 0), True)
        self.assertIn("[FALHOU] Tradução de nomes (DNS)", texto)
        self.assertIn("[não testado] Site abre", texto)
        self.assertNotRegex(texto, r"\d+\.\d+\.\d+\.\d+")


if __name__ == "__main__":
    unittest.main()
