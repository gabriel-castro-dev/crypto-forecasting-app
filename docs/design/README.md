# Design do produto

O design atual do **Investclaro** é a v4.

| O quê | Onde |
|---|---|
| Regras de interface (fonte única) | [Design.md](Design.md) |
| Marca | [brand/](brand/) |
| Telas em imagem | [mockups/v4/](mockups/v4/) |
| Protótipo navegável e tokens | [prototypes/v4/](prototypes/v4/) |
| Versões antigas | [archive/](archive/) e `mockups/current/` (telas da v3, até a v4 entrar no ar) |

## Implementar uma tela

1. Ler o `Design.md` inteiro.
2. Abrir o mockup e o HTML da tela.
3. Conferir na seção 13 se a API já entrega os dados.
4. Validar com a seção 15.

## Mudar o protótipo

Editar `prototypes/v4/src/` e rodar `node docs/design/prototypes/v4/src/build.mjs`. Os `.html` são gerados: não editar à mão. Se a tela mudar, atualizar também a imagem em `mockups/v4/`.
