# Lições técnicas dos conectores

Valem para qualquer condomínio. Foram aprendidas em testes reais de envio e leitura.

## Google Drive
- Não edita conteúdo de arquivo: atualizar = criar novo + mandar o antigo para a lixeira.
- Só move ou apaga arquivos que ele mesmo criou. Arquivo enviado à mão {{gestao.pelo_cargo}} fica onde está: registrar o id e pedir que mova manualmente.
- `read_file_content` pode voltar vazio logo depois de uma troca e corta arquivos grandes: usar `download_file_content`.
- Busca: sempre com `trashed = false`.
- Salvar arquivo baixado: `create_file` com `disableConversionToGoogleType: true` e o tipo MIME do arquivo.

## Gmail (envio pelo conector)
- O envio remove `<head>`, `<style>`, classes, o atalho `background:` e imagens de fundo. Sobrevivem `background-color` inline e `bgcolor`. Nunca usar texto branco ou muito claro: se o fundo sumir, o texto some junto.
- Imagem só funciona como anexo inline `cid:att0`, que precisa ser o anexo de índice 0. Por isso o texto do cabeçalho vai dentro da imagem.
- Links sempre diretos, nunca `google.com/url?q=`. Nunca `file://` nem caminho local. Nunca URL crua no texto visível: sempre âncora.
- Sem largura fixa em px (tabela, célula, div, imagem, botão): o app do celular encolhe o e-mail inteiro. Nada abaixo de 13px.
- Mandar também a versão texto (`body`) junto do HTML (`htmlBody`).
- `mailto` com mais de ~1.800 caracteres: dividir em dois botões. Quebra de linha no corpo do mailto: `%0D%0A`.
- Para conferir o que saiu: `get_message` com `FULL_CONTENT` depois do envio.
- Endereço de quem escreveu: copiar de `get_thread`, nunca da prévia da busca.

## Google Sheets
- Locale pt_BR. `append_values` para linha nova, `update_values` para completar uma linha existente.

## WhatsApp
- Sem API. Só links `wa.me` com o texto codificado.
