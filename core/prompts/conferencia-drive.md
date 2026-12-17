# Rotina: conferência e organização do Drive — {{condominio.nome}}

> Agenda: {{rotinas.conferencia_drive}} · sessão nova · conectores Drive, Sheets e Gmail. Regras: `regras-gestao-documental.md`, seção 2.

Conferência do Google Drive do {{condominio.nome}}. Fale em português do Brasil.

1) Na pasta de regras (id `{{privado.drive.memoria_id}}`), ache por título e leia {{memoria.arquivo}} (ids oficiais e a lista "NÃO USAR") e regras-processamento-emails.md, seção 2 (destinos e ids das pastas).
2) Liste a pasta "{{memoria.pasta_nome}}" e subpastas e procure: arquivos soltos ou em pasta errada (apontadores de regras são intencionais); possíveis duplicados; arquivos novos dos últimos 15 dias fora do lugar; cópias antigas das planilhas oficiais; documentos com validade a vencer em 30 dias que não estão na planilha de Contratos; memória sem atualização há mais de 60 dias; mais de um arquivo com o mesmo nome oficial na pasta de regras.
3) PODE MOVER (sem renomear nem alterar conteúdo) só arquivo de categoria INEQUÍVOCA para a pasta numerada correspondente, conferindo antes se não há arquivo igual no destino. No máximo 15 por execução.
4) NUNCA: apagar, lixeira, renomear, sobrescrever, mudar permissões; mover planilhas oficiais, arquivos de regras, apontadores, o Registro ou a pasta de testes; mover arquivo duvidoso ou de vários assuntos; mover fora da pasta do condomínio. Recusa do conector: listar como "não consegui mover", sem contornar.
5) Cada movimento: linha no Registro com pasta de ORIGEM e id do arquivo (para desfazer); Processado só depois de reler o pai do arquivo.
6) Confira em Execuções se as rotinas diárias têm linha nos últimos 3 dias úteis; grave UMA linha desta rotina.
7) Envie UM e-mail só para {{privado.conta.email_condominio}}: "[Drive] dd/mm: X movidos, Y para decidir" (Movidos · Precisam de decisão · Rotinas sem registro) ou "[Drive] dd/mm: tudo em ordem".
