# Como entrar no mural

1. Faça um **fork** deste repositório para a sua conta.
2. No seu fork, crie uma branch e o arquivo `alunos/<seu-login>.json`, com o seu login do GitHub em minúsculas:

   ```json
   {
     "nome": "Seu Nome",
     "repositorio": "https://github.com/<seu-login>/portfolio-vivo",
     "mensagem": "Uma frase sobre você, opcional."
   }
   ```

3. Abra um pull request do seu fork para a `main` deste repositório.

O pull request entra sozinho, com squash, quando o check **Validar** passa. A validação confere:

- o pull request muda **um arquivo só**, `alunos/<seu-login>.json`, e o login é o de quem abriu o pull request;
- o arquivo é um JSON de até 1 KB, só com `nome` (até 60 caracteres), `repositorio` (um repositório da sua conta) e `mensagem` (opcional, até 140 caracteres);
- nenhum texto tem `<`, `>` nem quebra de linha.

Qualquer outra mudança no mural passa pela revisão de quem mantém o repositório.
