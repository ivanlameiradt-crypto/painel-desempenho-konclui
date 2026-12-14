# -*- coding: utf-8 -*-
"""Testes da tranca do painel. Rodar: python teste_trancar.py"""
import base64, re, unittest

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import trancar

SENHA = "frase de teste bem comprida"
HTML = "<html><body>Fulano de Tal 93% · Não iniciado</body></html>"

def abrir(pagina, senha):
    iv = base64.b64decode(re.search(r'IV="([^"]+)"', pagina).group(1))
    dados = base64.b64decode(re.search(r'DADOS="([^"]+)"', pagina).group(1))
    return AESGCM(trancar.derivar(senha)).decrypt(iv, dados, None).decode("utf-8")

class Tranca(unittest.TestCase):
    def test_nome_nao_aparece_na_pagina(self):
        self.assertNotIn("Fulano", trancar.trancar(HTML, SENHA))

    def test_senha_nao_aparece_na_pagina(self):
        self.assertNotIn(SENHA, trancar.trancar(HTML, SENHA))

    def test_senha_certa_abre(self):
        self.assertEqual(abrir(trancar.trancar(HTML, SENHA), SENHA), HTML)

    def test_senha_errada_nao_abre(self):
        with self.assertRaises(InvalidTag):
            abrir(trancar.trancar(HTML, SENHA), SENHA + "x")

    def test_bom_e_espacos_sao_ignorados(self):
        self.assertEqual(abrir(trancar.trancar(HTML, "﻿ " + SENHA + "\n"), SENHA), HTML)

    def test_sem_senha_ou_curta_nao_gera_pagina(self):
        for ruim in (None, "", "   ", "123456", "a" * 11):
            with self.assertRaises(ValueError):
                trancar.trancar(HTML, ruim)

    def test_cada_publicacao_embaralha_diferente(self):
        self.assertNotEqual(trancar.trancar(HTML, SENHA), trancar.trancar(HTML, SENHA))

if __name__ == "__main__":
    unittest.main()
