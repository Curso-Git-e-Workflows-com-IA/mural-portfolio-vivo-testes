#!/usr/bin/env python3
"""Valida o pull request de um aluno no Mural: um arquivo só, alunos/<login>.json, com nome, repositorio e mensagem.

Uso: python3 validar_aluno.py <owner/repo> <número do PR> [<sha esperado da cabeça>]
Lê tudo pela API (gh api, com o GH_TOKEN do workflow): o código do pull request nunca é executado, só lido como dado.
Sai com 0 se o pull request é válido; com 1 e a lista de problemas, se não é.
"""
import base64
import json
import re
import subprocess
import sys

MAX_BYTES = 1024
CAMPOS = {'nome': (1, 60), 'repositorio': (1, 200), 'mensagem': (0, 140)}
OBRIGATORIOS = {'nome', 'repositorio'}


def api(rota: str, paginar: bool = False):
    cmd = ['gh', 'api', rota] + (['--paginate', '--slurp'] if paginar else [])
    saida = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    dado = json.loads(saida)
    return [x for pagina in dado for x in pagina] if paginar else dado


def problemas(repo: str, numero: str, sha_esperado: str | None) -> list[str]:
    pr = api(f'repos/{repo}/pulls/{numero}')
    login = pr['user']['login'].lower()
    sha = pr['head']['sha']
    erros = []
    if pr['state'] != 'open':
        return ['o pull request não está aberto']
    if pr['base']['ref'] != 'main':
        erros.append('o pull request precisa ir para a main')
    if sha_esperado and sha != sha_esperado:
        return [f'a cabeça do pull request mudou ({sha[:7]}): a validação vale para outro commit']
    arquivos = api(f'repos/{repo}/pulls/{numero}/files', paginar=True)
    esperado = f'alunos/{login}.json'
    if len(arquivos) != 1:
        nomes = ', '.join(a['filename'] for a in arquivos[:10])
        return erros + [f'o pull request muda {len(arquivos)} arquivos ({nomes}); o mural aceita só {esperado}']
    arq = arquivos[0]
    if arq['filename'] != esperado:
        return erros + [f'o arquivo é {arq["filename"]}; o seu é {esperado}']
    if arq['status'] not in ('added', 'modified'):
        return erros + [f'o arquivo foi {arq["status"]}: o mural só aceita criar ou editar o seu arquivo']
    # a árvore do commit traz o modo: link simbólico (120000) e submódulo ficam de fora. A API de conteúdo não serve
    # aqui: para um link simbólico, ela devolve o arquivo para onde ele aponta.
    head_repo = pr['head']['repo']['full_name']
    arvore = api(f'repos/{head_repo}/git/trees/{sha}?recursive=1')
    if arvore.get('truncated'):
        return erros + ['a árvore do repositório veio truncada: a validação não consegue conferir o arquivo']
    item = next((t for t in arvore['tree'] if t['path'] == esperado), None)
    if item is None or item['type'] != 'blob' or item['mode'] not in ('100644', '100755'):
        return erros + [f'{esperado} precisa ser um arquivo comum (modo {item and item["mode"]})']
    if item['size'] > MAX_BYTES:
        return erros + [f'{esperado} tem {item["size"]} bytes; o limite é {MAX_BYTES}']
    blob = api(f'repos/{head_repo}/git/blobs/{item["sha"]}')
    try:
        texto = base64.b64decode(blob['content']).decode('utf-8')
        dado = json.loads(texto)
    except (ValueError, UnicodeDecodeError) as e:
        return erros + [f'{esperado} não é um JSON válido em UTF-8 ({e.__class__.__name__})']
    if not isinstance(dado, dict):
        return erros + ['o JSON precisa ser um objeto, entre chaves']
    sobra = set(dado) - set(CAMPOS)
    if sobra:
        erros.append(f'campos que o mural não aceita: {", ".join(sorted(sobra))}')
    falta = OBRIGATORIOS - set(dado)
    if falta:
        erros.append(f'faltam os campos: {", ".join(sorted(falta))}')
    for campo, (minimo, maximo) in CAMPOS.items():
        if campo not in dado:
            continue
        valor = dado[campo]
        if not isinstance(valor, str):
            erros.append(f'{campo} precisa ser um texto')
            continue
        if not minimo <= len(valor) <= maximo:
            erros.append(f'{campo} precisa ter de {minimo} a {maximo} caracteres (tem {len(valor)})')
        if re.search(r'[<>\x00-\x1f\x7f]', valor):
            erros.append(f'{campo} tem <, > ou um caractere de controle')
    repo_aluno = dado.get('repositorio')
    if isinstance(repo_aluno, str) and not re.fullmatch(rf'https://github\.com/{re.escape(login)}/[A-Za-z0-9._-]{{1,100}}',
                                                         repo_aluno, re.IGNORECASE):
        erros.append(f'repositorio precisa ser um repositório da sua conta: https://github.com/{login}/<nome>')
    return erros


def main() -> None:
    repo, numero = sys.argv[1], sys.argv[2]
    sha = sys.argv[3] if len(sys.argv) > 3 else None
    erros = problemas(repo, numero, sha)
    if erros:
        print('O pull request não entra no mural:')
        for e in erros:
            print(f'- {e}')
        sys.exit(1)
    print('O pull request está pronto para o mural.')


if __name__ == '__main__':
    main()
