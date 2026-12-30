# Design do produto

O design atual do **Investclaro** é a v5.

| O quê | Onde |
|---|---|
| Regras de interface (fonte única) | [Design.md](Design.md) |
| Componentes prontos do site | [componentes-v5.md](componentes-v5.md) |
| Marca | [brand/](brand/) |
| Telas em imagem | [mockups/v5/final/](mockups/v5/final/) |
| Protótipo navegável e tokens | [prototypes/v5/final/](prototypes/v5/final/) |
| Versões antigas | [archive/](archive/), `mockups/v4/` e `mockups/current/` |

## Implementar uma tela

1. Ler o `Design.md` inteiro.
2. Abrir o mockup e o HTML da tela.
3. Conferir na seção 12 se a API já entrega os dados.
4. Validar com a seção 13.

## Mudar o protótipo

Editar `prototypes/v5/src/` e rodar `node docs/design/prototypes/v5/src/build.mjs`. Os `.html` são gerados: não editar à mão. Se a tela mudar, refazer a imagem com `python docs/design/prototypes/v5/src/fotos.py`.
