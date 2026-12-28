# Diagnóstico de rede: testa a internet na ordem certa e escreve o chamado pronto.
# Uso:  python diagnostico.py              (testa o seu computador)
#       python diagnostico.py --simular dns  (mostra um exemplo de falha)
import argparse
import html
import platform
import re
import socket
import subprocess
from datetime import datetime
from pathlib import Path

WINDOWS = platform.system() == "Windows"

# Cada etapa: nome, o que significa quando falha, o que fazer
ETAPAS = {
    "ip": ("Computador recebeu endereço IP",
           "O computador não recebeu um endereço da rede (DHCP).",
           "Confira o cabo ou o Wi-Fi e reinicie o roteador. Depois rode: ipconfig /renew"),
    "gateway": ("Roteador responde",
                "O computador não fala com o roteador. A falha está na rede local.",
                "Confira cabo, conector, Wi-Fi e as luzes do roteador."),
    "internet": ("Saída para a internet",
                 "A rede local funciona, mas não há saída para a internet.",
                 "Reinicie o modem. Se continuar, abra chamado na operadora."),
    "dns": ("Tradução de nomes (DNS)",
            "A internet funciona, mas os nomes dos sites não são encontrados.",
            "Rode: ipconfig /flushdns. Se continuar, revise o servidor DNS configurado."),
    "site": ("Site abre",
             "A conexão está boa, mas o site testado não respondeu.",
             "Teste outro site. Se só um falhar, o problema é do site, do proxy ou do firewall."),
}
ORDEM = list(ETAPAS)


def rodar(comando):
    """Executa um comando e devolve o texto da resposta."""
    try:
        saida = subprocess.run(comando, capture_output=True, timeout=15)
        return saida.returncode, saida.stdout.decode("cp850" if WINDOWS else "utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def ping(destino):
    """Devolve (respondeu, tempo em milissegundos)."""
    comando = ["ping", "-n" if WINDOWS else "-c", "2", destino]
    codigo, texto = rodar(comando)
    # O Windows pode devolver sucesso com "host inacessível"; a resposta real traz TTL
    respondeu = codigo == 0 and "ttl=" in texto.lower()
    tempos = re.findall(r"(?:tempo|time)[=<]\s*([\d.,]+)", texto, re.I)
    return respondeu, float(tempos[-1].replace(",", ".")) if tempos else None


def descobrir_ip():
    """Descobre o IP usado pelo computador. Nenhum dado é enviado."""
    conexao = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        conexao.connect(("8.8.8.8", 80))
        return conexao.getsockname()[0]
    except OSError:
        return None
    finally:
        conexao.close()


def achar_gateway(texto, windows=WINDOWS):
    """Lê a tabela de rotas e devolve o endereço do roteador."""
    if windows:
        achado = re.search(r"^\s*0\.0\.0\.0\s+0\.0\.0\.0\s+(\d+\.\d+\.\d+\.\d+)", texto, re.M)
    else:
        achado = re.search(r"default via (\d+\.\d+\.\d+\.\d+)", texto)
    return achado.group(1) if achado else None


def testar_ip():
    ip = descobrir_ip()
    # 169.254 é o endereço que o Windows inventa quando o DHCP não responde
    return bool(ip) and not ip.startswith("169.254."), None


def testar_gateway():
    comando = ["route", "print", "-4", "0.0.0.0"] if WINDOWS else ["ip", "route"]
    gateway = achar_gateway(rodar(comando)[1])
    if not gateway:
        return False, None
    respondeu, tempo = ping(gateway)
    # Alguns roteadores ignoram ping. Se a internet responde, o roteador está funcionando
    return respondeu or testar_internet()[0], tempo


def testar_internet():
    return ping("8.8.8.8")


def testar_dns():
    try:
        socket.gethostbyname("www.google.com")
        return True, None
    except OSError:
        return False, None


def testar_site():
    try:
        inicio = datetime.now()
        socket.create_connection(("www.google.com", 443), timeout=5).close()
        return True, (datetime.now() - inicio).total_seconds() * 1000
    except OSError:
        return False, None


TESTES = {"ip": testar_ip, "gateway": testar_gateway, "internet": testar_internet,
          "dns": testar_dns, "site": testar_site}


def diagnosticar(simular=None):
    """Testa na ordem e para na primeira falha, como um técnico faria."""
    resultados = []
    for etapa in ORDEM:
        if simular:
            ok, tempo = etapa != simular, None
        else:
            ok, tempo = TESTES[etapa]()
        resultados.append((etapa, ok, tempo))
        if not ok:
            return resultados, etapa
    return resultados, None


def escrever_chamado(resultados, falha, quando, simulado):
    linhas = ["CHAMADO DE REDE" + (" (SIMULAÇÃO)" if simulado else ""),
              f"Data: {quando:%d/%m/%Y %H:%M}", ""]
    if falha:
        _, causa, acao = ETAPAS[falha]
        linhas += [f"Problema: {causa}", f"O que fazer: {acao}"]
    else:
        linhas += ["Problema: nenhum. Todos os testes passaram."]
    linhas += ["", "Testes feitos:"]
    for etapa, ok, tempo in resultados:
        extra = f" ({tempo:.0f} ms)" if tempo is not None else ""
        linhas.append(f"  [{'OK' if ok else 'FALHOU'}] {ETAPAS[etapa][0]}{extra}")
    for etapa in ORDEM[len(resultados):]:
        linhas.append(f"  [não testado] {ETAPAS[etapa][0]}")
    return "\n".join(linhas) + "\n"


def escrever_relatorio(resultados, falha, chamado, simulado):
    """Preenche o modelo HTML com o resultado."""
    feitos = {etapa: (ok, tempo) for etapa, ok, tempo in resultados}
    itens = []
    for etapa in ORDEM:
        ok, tempo = feitos.get(etapa, (None, None))
        classe, texto = {True: ("ok", "OK"), False: ("falha", "Falhou"),
                         None: ("espera", "Não testado")}[ok]
        if tempo is not None:
            texto += f" · {tempo:.0f} ms"
        itens.append(f'<li class="{classe}"><span class="marca"></span>'
                     f'<b>{ETAPAS[etapa][0]}</b><em>{texto}</em></li>')
    if falha:
        titulo, acao = ETAPAS[falha][1], ETAPAS[falha][2]
    else:
        titulo, acao = "Tudo certo com a sua conexão.", "Os cinco testes passaram."
    modelo = Path(__file__).with_name("modelo.html").read_text(encoding="utf-8")
    trocas = {"{{estado}}": "falha" if falha else "ok", "{{titulo}}": html.escape(titulo),
              "{{acao}}": html.escape(acao), "{{itens}}": "\n".join(itens),
              "{{chamado}}": html.escape(chamado),
              "{{aviso}}": "Exemplo simulado" if simulado else "Teste real"}
    for chave, valor in trocas.items():
        modelo = modelo.replace(chave, valor)
    return modelo


def main():
    leitor = argparse.ArgumentParser(description="Diagnóstico de rede passo a passo")
    leitor.add_argument("--simular", choices=ORDEM, help="mostra um exemplo de falha nesta etapa")
    simular = leitor.parse_args().simular

    print("Testando a rede..." if not simular else f"Simulando falha em: {simular}")
    resultados, falha = diagnosticar(simular)
    chamado = escrever_chamado(resultados, falha, datetime.now(), bool(simular))
    Path("chamado.txt").write_text(chamado, encoding="utf-8")
    Path("relatorio.html").write_text(
        escrever_relatorio(resultados, falha, chamado, bool(simular)), encoding="utf-8")
    print("\n" + chamado)
    print("Pronto: abra relatorio.html no navegador. O texto está em chamado.txt")


if __name__ == "__main__":
    main()
