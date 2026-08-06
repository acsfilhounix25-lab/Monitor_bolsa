# GitHub setup

Se o comando de push falhar com erro de autenticação, siga estes passos:

1. Crie o repositório no GitHub.
2. No terminal, execute:

```bash
cd /home/genesis/Prg/Broker/terminal_trader
git remote set-url origin https://github.com/SEU_USUARIO/monitor-bolsa.git
```

3. Em seguida, faça o push com autenticação interativa:

```bash
git push -u origin main
```

Se o GitHub pedir login, use um Personal Access Token em vez da senha.
