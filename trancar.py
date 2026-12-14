# -*- coding: utf-8 -*-
"""
Tranca o painel com senha, mantendo o GitHub Pages.
O site publicado leva só o conteúdo EMBARALHADO (AES-GCM, chave tirada da senha por
PBKDF2-SHA512) e uma tela que pede a senha e desembaralha no próprio navegador.
A senha vem do segredo PAINEL_SENHA; ela nunca é gravada no site nem no repositório.
"""
import base64, hashlib, os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

VOLTAS = 220_000
# Sal fixo (não precisa ser segredo): assim o "lembrar neste aparelho" vale até a senha mudar.
SAL = b"painel-desempenho-konclui/v1"
MINIMO = 12  # o arquivo é público: senha curta seria adivinhada por tentativa

def limpar_senha(senha):
    """Tira o sinal invisível (BOM) e espaços das pontas, comuns em senha colada."""
    return (senha or "").replace("﻿", "").strip()

def derivar(senha):
    return hashlib.pbkdf2_hmac("sha512", senha.encode("utf-8"), SAL, VOLTAS, 32)

def trancar(html, senha):
    senha = limpar_senha(senha)
    if len(senha) < MINIMO:
        raise ValueError(f"a senha do painel precisa de pelo menos {MINIMO} caracteres")
    html = html.replace("</body>", SAIR + "</body>", 1)
    iv = os.urandom(12)
    cifrado = AESGCM(derivar(senha)).encrypt(iv, html.encode("utf-8"), None)
    b64 = lambda b: base64.b64encode(b).decode("ascii")
    return (TELA.replace("__SAL__", b64(SAL)).replace("__VOLTAS__", str(VOLTAS))
                .replace("__IV__", b64(iv)).replace("__DADOS__", b64(cifrado)))

# Vai junto, embaralhado, no rodapé do painel: esquece a senha lembrada e volta para a tela de entrada.
SAIR = ('<p style="text-align:center;margin:14px 0"><button type="button" '
        'style="min-height:48px;padding:0 20px;font-size:14px;border-radius:10px;border:1px solid #2a2f3a;'
        'background:#20242e;color:#e8eaed;cursor:pointer" '
        "onclick=\"try{localStorage.removeItem('painel-konclui-chave')}catch(e){}location.reload()\">"
        'Sair deste aparelho</button></p>')

TELA = r"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Painel de Desempenho — entrar</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{font:16px/1.5 system-ui,-apple-system,'Segoe UI',sans-serif;background:#0f1117;color:#e8eaed;
       min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px}
  form{background:#181b23;border:1px solid #2a2f3a;border-radius:14px;padding:26px 22px;width:100%;max-width:360px}
  h1{font-size:19px;margin-bottom:16px}
  label{display:block;font-size:14px;color:#9aa0ac;margin-bottom:6px}
  input[type=password],input[type=text]{width:100%;font-size:18px;padding:12px;border-radius:10px;
       border:1px solid #2a2f3a;background:#20242e;color:#e8eaed}
  .op{display:flex;align-items:center;gap:10px;min-height:48px;font-size:14px;color:#e8eaed;margin:0}
  .op input{width:20px;height:20px}
  button{width:100%;min-height:48px;font-size:16px;font-weight:700;border:0;border-radius:10px;
       background:#2a6fc4;color:#fff;cursor:pointer}
  button:disabled{opacity:.6}
  #msg{min-height:24px;margin-top:10px;font-size:14px;color:#f0a39a}
</style>
</head>
<body>
<form id="f">
  <h1>Painel de Desempenho</h1>
  <label for="s">Senha</label>
  <input id="s" type="password" autocomplete="current-password" autocapitalize="off" required>
  <label class="op"><input id="ver" type="checkbox">Mostrar a senha</label>
  <label class="op"><input id="lembrar" type="checkbox">Lembrar neste aparelho</label>
  <button id="b">Entrar</button>
  <div id="msg" role="alert"></div>
  <noscript>Este painel precisa do JavaScript ligado.</noscript>
</form>
<script>
(function(){
  var SAL="__SAL__", VOLTAS=__VOLTAS__, IV="__IV__", DADOS="__DADOS__", GUARDA="painel-konclui-chave";
  var f=document.getElementById('f'), s=document.getElementById('s'), b=document.getElementById('b'),
      msg=document.getElementById('msg'), lembrar=document.getElementById('lembrar');
  function bytes(t){var r=atob(t),a=new Uint8Array(r.length);for(var i=0;i<r.length;i++)a[i]=r.charCodeAt(i);return a;}
  function texto(a){var r='';for(var i=0;i<a.length;i++)r+=String.fromCharCode(a[i]);return btoa(r);}
  function guardado(){try{return localStorage.getItem(GUARDA);}catch(e){return null;}}
  function guardar(v){try{if(v)localStorage.setItem(GUARDA,v);else localStorage.removeItem(GUARDA);}catch(e){}}
  async function derivar(senha){
    var base=await crypto.subtle.importKey('raw',new TextEncoder().encode(senha),'PBKDF2',false,['deriveBits']);
    return new Uint8Array(await crypto.subtle.deriveBits({name:'PBKDF2',salt:bytes(SAL),iterations:VOLTAS,hash:'SHA-512'},base,256));
  }
  async function abrir(chave){
    var k=await crypto.subtle.importKey('raw',chave,'AES-GCM',false,['decrypt']);
    var claro=await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes(IV)},k,bytes(DADOS));
    var html=new TextDecoder().decode(claro);
    document.open();document.write(html);document.close();
  }
  document.getElementById('ver').addEventListener('change',function(){s.type=this.checked?'text':'password';});
  f.addEventListener('submit',async function(e){
    e.preventDefault();
    b.disabled=true;b.textContent='Abrindo...';msg.textContent='';
    try{
      var chave=await derivar(s.value.replace(/﻿/g,'').trim());
      var copia=texto(chave), quer=lembrar.checked;
      await abrir(chave);
      guardar(quer?copia:null);
    }catch(err){
      b.disabled=false;b.textContent='Entrar';
      msg.textContent='Senha errada. Tente de novo.';
      s.select();
    }
  });
  var antes=guardado();
  // Só depois de a página terminar de carregar: antes disso o document.write soma em vez de trocar.
  if(antes){ window.addEventListener('load',function(){ setTimeout(function(){ abrir(bytes(antes)).catch(function(){guardar(null);}); },0); }); }
})();
</script>
</body>
</html>"""
