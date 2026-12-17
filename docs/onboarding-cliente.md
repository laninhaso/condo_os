# Como um condomínio novo entra no sistema (Gmail e conta do condomínio)

Este documento responde: o cliente tem uma conta Google do condomínio; como damos acesso ao sistema sem pedir que a síndica use terminal, e quem é dono de quê.

## Quem faz o quê

| Papel | Faz | Nunca faz |
|---|---|---|
| **Operador** (quem roda o motor) | Mantém **um** app OAuth no Google Cloud, serve a todos os condomínios. Roda `gmail-convite` e `gmail-concluir`. Guarda os segredos no Keychain da máquina onde o motor roda. | Pedir ou guardar a senha da conta do condomínio. |
| **Síndica** | Abre um link, entra com a conta do condomínio, clica em permitir e devolve um endereço colado no WhatsApp/Telegram. | Instalar nada, abrir terminal, ver código ou chave. |
| **Conta Google do condomínio** | Pertence ao **condomínio** (muda de síndica a cada mandato). | Ficar em nome do operador. |

## Fluxo: convite por link (padrão)

1. **Uma vez por operador:** criar o app OAuth (tipo "App para computador", escopo `gmail.modify`, publicado em "In production") e rodar `condoos gmail-operador` (guarda `client_id` e `client_secret` no Keychain, sob `_operador`).
2. **Por condomínio:** `condoos gmail-convite <id>`. Gera o link (PKCE; o `verifier` fica em `data/<id>/convite-gmail.json`, 600) e uma **mensagem pronta em português** para mandar à síndica.
3. **Síndica:** abre o link, entra com a conta do condomínio, clica em "Avançado → Acessar" (aviso de app não verificado, normal nesta fase) e "Continuar". A última página "não carrega"; ela copia o endereço da barra (`http://127.0.0.1:8765/?code=...`) e devolve.
4. **Operador:** `condoos gmail-concluir <id>` (cola o endereço, sem eco). O sistema troca o código, **confere que a conta autorizada é a do condomínio** (se for outra, não guarda nada), guarda o refresh token no Keychain e apaga o convite.

Por que é seguro mandar o endereço pelo WhatsApp: o código vale poucos minutos, é de uso único e só funciona junto com o `verifier` (PKCE) e o `client_secret`, que ficam só com o operador.

## E se a síndica não tem conta do condomínio?

Criar a conta **com** a síndica numa chamada de 10 minutos, não por ela:

- o e-mail de recuperação e o telefone/2FA são **da síndica** (ou do condomínio), nunca do operador;
- o nome da conta é do condomínio (ex.: `condominio.<nome>@gmail.com`); a senha é definida pela síndica na hora;
- a conclusão do convite pode ser feita na mesma chamada.

**Não recomendado:** o operador criar a conta e entregar as credenciais. Problemas: a conta guarda dado do condomínio (LGPD: o controlador é o condomínio, não o operador); a troca de síndica exige trocar senha e recuperação de uma conta que o operador conhece; criar muitas contas em série dispara verificação de telefone e bloqueio do Google; e o operador passa a ser o ponto único de falha. Serve só para **testes do próprio operador** (ex.: a conta do Yellow Village).

## Alternativas avaliadas

| Opção | Resultado |
|---|---|
| Síndica instala e roda `condoos` no Mac dela | Descartada: exige terminal e manutenção local. |
| Cada condomínio cria o próprio app no Google Cloud | Descartada: complexo demais para o cliente. |
| Senha de app (IMAP/SMTP) | Descartada: exige 2FA e mexer em configurações; Workspace costuma bloquear; escopo largo demais. |
| Prompt que a síndica cola numa IA para executar | Só serve ao modo "agente na nuvem" do Green hoje (conectores do Claude). O motor determinístico não usa conectores; ali o caminho é o convite. |
| Sessão remota com Claude in Chrome no navegador do cliente | Possível para quem insiste em ser guiado, mas o clique de autorizar é sempre do dono da conta. |

## Limites e riscos conhecidos

- **Testado com o Google real** (Yellow Village): convite, conclusão, envio e leitura de anexo. Achado: o botão "Publish app" fica desativado até completar o Branding (domínio verificado, página inicial e política de privacidade). Sem isso o app fica em "Testing": token de 7 dias e só contas cadastradas em Test users. Para clientes reais é preciso um domínio do operador (CO-064).

- App OAuth sem verificação do Google: tela de aviso e limite de 100 usuários autorizados. Para crescer, o Google exige verificação do app (escopo restrito `gmail.modify` pede avaliação de segurança). Alternativa de menor escopo: `gmail.readonly` + `gmail.send` (o `readonly` também é restrito).
- Revogar: a síndica remove o acesso em myaccount.google.com/permissions; o sistema passa a falhar com erro claro. Falta o comando `gmail-revogar` e o job que avisa a expiração (tickets CO-060 e CO-061).
- Troca de síndica: o refresh token pertence à conta do condomínio, então nada muda; só atualizar `gestao.*` e o destinatário.
- Onde roda o motor: no Mac do operador (modo sombra e piloto). Para vários clientes, mover para um servidor próprio (ticket CO-062); o fluxo do convite não muda.
