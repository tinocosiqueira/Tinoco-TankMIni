# HyperRig customizado para Tank Mini

## Base e versão

Esta branch importa a fonte oficial HyperRig no commit `c1b318099bde1a0db3718ffefc646a6ccda11a66` (base 0.9.0) e mantém `main` sem alterações. A versão de produto configurada nesta branch é `0.9.1`, seguindo a versão semântica exigida pelo fluxo de release. Isso **não** corresponde à numeração numérica de firmware `1100` pedida anteriormente; o número 1100 não foi implementado nem validado.

## Alterações

- Persistência e edição de cor de preset e cena pelo editor, com os dados de cor armazenados separadamente dos parâmetros de áudio.
- O preset factory Clean original permanece intacto. Foi acrescentado o preset independente **Clean Pedal Platform (External)** para usar wah, drive ou compressor externos, mantendo o amp Clean nativo e os blocos de cab, delay e reverb disponíveis.
- Foram acrescentados presets de referência Twin 65, JTM45, JCM800, JCM900 e JCM2000 DSL. Eles reutilizam os IDs nativos Clean, Brit e Hi Gain; são pontos de partida aproximados, não novos algoritmos nem emulações testadas em equipamento.
- A correção de segurança do fluxo temporário renomeia o índice de preset para `slot` no comando `PSAVE`, conforme a validação de comandos existente.

A configuração de **MIDI Learn** por função/parâmetro e a tabela de comandos MIDI personalizada não foram implementadas nesta alteração. As capacidades MIDI disponíveis continuam sendo as da fonte HyperRig importada.

## Testes

No branch importado, a suíte Python completa passou com **200 testes aprovados, 49 ignorados e 309 subtestes aprovados**. Também passaram o teste Node do arquivo de presets, verificações de sintaxe JavaScript, a checagem do gerador de presets e `git diff --check`.

## Build e instalador

Ainda não há firmware `.fwsc`, pacote instalador Windows ou aplicativo desktop customizado produzido nesta entrega. O fluxo oficial precisa do asset `HyperRig-MINI-v4-inputs-02.zip` que corresponda exatamente ao selo em `release/mini-v4-inputs.lock.json` (SHA-256 do arquivo: `54a9de7a7288f054a32fc165f9511c4c9f0df54c328d8533f9389dff7af913b7`). O asset não está disponível no repositório nem no release upstream consultado.

Para habilitar o build, o proprietário precisa obter esse arquivo exato e anexá-lo a um release draft no repositório `tinocosiqueira/Tinoco-TankMIni` com tag `build-inputs-mini-v4-02` e nome de asset `HyperRig-MINI-v4-inputs-02.zip`. Não substitua o arquivo por um editor recompilado ou alterado: o builder valida o hash e os hashes internos.

O workflow foi importado e configurado para aceitar esta branch, mas o GitHub não o expõe atualmente na lista de Actions: o arquivo só existe nesta branch, enquanto `main` permanece intacta. Para execução manual pela interface/API de Actions, será necessário disponibilizar um workflow no branch padrão; isso não foi feito para respeitar a decisão de preservar `main`. Nenhum build foi iniciado.

O sandbox usado para esta etapa é ARM64 e não possui `/usr/bin/qemu-x86_64-static`, necessário ao wrapper do toolchain x86-64 presente no ambiente. Portanto, não foi possível validar aqui a compilação nativa do firmware. O pacote final só deve ser considerado pronto depois que o workflow completo e suas verificações terminarem com sucesso; ainda não houve teste em um Tank Mini físico.
