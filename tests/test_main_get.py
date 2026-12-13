"""Testes com unittest. Os de banco só rodam com DB_SERVER definido."""

import os
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import main_get


class SemBanco(unittest.TestCase):
    def test_separa_lotes_por_go(self):
        self.assertEqual(main_get.separar_lotes("SELECT 1\nGO\nSELECT 2\n  go -- fim\n"), ["SELECT 1", "SELECT 2"])

    def test_escapa_senha_com_caracteres_especiais(self):
        env = {"DB_SERVER": "s", "DB_NAME": "d", "DB_USER": "u", "DB_PASS": "a;b}c"}
        self.assertIn("PWD={a;b}}c};", main_get.montar_conexao(env))

    def test_avisa_variavel_ausente(self):
        with self.assertRaisesRegex(ValueError, "DB_PASS"):
            main_get.montar_conexao({"DB_SERVER": "s", "DB_NAME": "d", "DB_USER": "u"})

    def test_csv_brasileiro(self):
        with tempfile.TemporaryDirectory() as pasta:
            destino = Path(pasta) / "r.csv"
            main_get.salvar_csv(destino, ["a", "b"], [(Decimal("1.50"), "=1+1")])
            self.assertEqual(destino.read_text(encoding="utf-8-sig").splitlines(), ["a;b", "1,50;'=1+1"])


@unittest.skipUnless(os.getenv("DB_SERVER"), "DB_SERVER não definida")
class ComBanco(unittest.TestCase):
    def setUp(self):
        import pyodbc

        self.pyodbc = pyodbc
        self.conexao = pyodbc.connect(main_get.montar_conexao(os.environ))
        self.addCleanup(self.conexao.close)

    def rodar(self, script, limite=10):
        return list(main_get.executar(self.conexao, script, limite))

    def test_varios_resultados_e_limite(self):
        primeiro, segundo = self.rodar("SELECT ID FROM dbo.PEDIDOS ORDER BY ID\nGO\nSELECT 1 AS um", 2)
        self.assertEqual([linha[0] for linha in primeiro[1]], [1, 2])
        self.assertTrue(primeiro[2])
        self.assertFalse(segundo[2])

    def test_login_de_leitura_nao_apaga(self):
        with self.assertRaises(self.pyodbc.Error):
            self.rodar("SELECT 1; DELETE FROM dbo.PEDIDOS")

    def test_programa_completo_com_csv(self):
        with tempfile.TemporaryDirectory() as pasta:
            self.assertEqual(main_get.main(["--csv", pasta]), 0)
            self.assertTrue((Path(pasta) / "resultado_1.csv").exists())

    def test_erro_de_sql_devolve_codigo_1(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "ruim.sql"
            arquivo.write_text("SELECT * FROM nao_existe", encoding="utf-8")
            self.assertEqual(main_get.main([str(arquivo)]), 1)


if __name__ == "__main__":
    unittest.main()
