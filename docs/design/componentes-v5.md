# Componentes comuns da v5

O que existe em `web/app` e como usar. Regras visuais: [Design.md](Design.md). Todos aparecem em `/amostra`, com `pnpm dev`; a página não vai para o site publicado. O código de exemplo está em `web/app/amostra/ComponentSamples.vue`.

## Cor, letra e forma

- **Cor por classe:** só por `classFill(classe)` ou `CLASS_LOOK[classe]` (`label`, `plural`, `fill`), de `utils/asset-class.ts`. Já traz a cor do texto em cima. Sem classe, fica neutro.
- **Classes de CSS:** `bg-sun text-on-sun` (selecionado, atual), `bg-unread`, `bg-surface-2`, `text-toned` (apoio), `text-rise` e `text-fall` (texto), `bg-rise-bar` e `bg-fall-bar` (barra), `border-line`, `rounded-panel` (14), `rounded-control` (10), `rounded-option` (6).
- **Letra:** `ic-value` (total), `ic-lead` (frase do topo), `ic-h1`, `ic-h2`, `ic-h2-2` (seção de apoio), `ic-h3`, `ic-meta` (nota e data).
- **Blocos:** `ic-block` é o bloco neutro cheio; botão secundário dentro dele fica branco sozinho. `ic-facts` arruma um `<dl>`. `ic-panel`, com borda, é da v4: não usar em tela nova.
- **Larguras:** `md` 768, `wide` 1100, `desk` 1361 (cabe a ficha ao lado da lista), `big` 1700 (monitor de 1080p: a letra da raiz cresce). Medida em `rem`, não em px; em gráfico, `rem()` e `rootScale()` de `utils/scale.ts`.
- **Ícones:** `i-ph-…-bold`; `-fill` só no item atual.

## Componentes

| Componente | Propriedades | Slots e eventos |
|---|---|---|
| `ScreenHeader` | `title`, `portfolio` (mostra o nome da carteira), `profile` (botão do Perfil no celular, só no Início), `back`, `barTitle`, `search` e `bell` (`false` esconde; o Início esconde o sino sem carteira e em erro da tela) | `actions` (botões), padrão (controle largo, desce no celular) |
| `PortfolioSwitcher` | nenhuma; já vem em `ScreenHeader portfolio` | |
| `NotificationsBell` | nenhuma; já vem em `ScreenHeader` | |
| `NoticeItem` | `notice`, `look`: `now` (Início), `short` e `full` (sino) | `actions`; `open` |
| `TileRow` | `title`, `assetClass`, `date` ou `code`, `to` (tela) ou `href` (outra aba), `spoken`; vai em `<ul>` | padrão (frase), `title`, `end` (à direita) |
| `ClassTile` | `assetClass`, `date` ou `code`, `size`: `md`, `sm`, `bell`, `bell-short` | |
| `ClassTag` | `assetClass`, `code` | |
| `ClassBlock` | `assetClass`, `value`, `result`, `weight`, `compact`, `v-model:pressed` | |
| `GroupedTable` | `label`, `nameLabel`, `columns`, `groups`, `selected`, `compact`, `problems` (parte que não carregou), `v-model:filter` | `cell`, `total`, `mobile`, `note`; `select`, `retry` |
| `FundQuestion` | `fundName`, `options`, `busy`, `problem`, `confirm` | padrão; `answer` (CNPJ ou `null`) |
| `DetailPanel` | `title`, `assetClass`, `v-model:open` | `value`, `note`, padrão, `actions` |
| `MonthBars` | `months` (`month`, `value`, `total`, `pct`: aparece com valores ocultos), `height`, `startNote`, `mobileCount` | |
| `AssetBars` | `items` (`symbol`, `assetClass`, `value`, `pct`) | |
| `MoneyValue` | `value`, `personal`, `sign`, `decimals`, `currency`, `plain` (sem R$) | |
| `ChangeValue` | `value`, `decimals` | |
| `LinkTabs` | `label`, `items` (`label`, `to`, `active`) | |
| `SegmentedControl` | `options`, `label`, `block`, `disabled`, `v-model` | |
| `AppNotice` | `kind`: `next`, `error`, `done`; `title`, `description`, `icon` | padrão, `actions` |
| `DataState` | `source`, `loadingLabel`, `errorTitle`, `unavailableTitle`, `page` (o erro é da tela inteira) | padrão, `skeleton`, `missing`, `unavailable` |
| `EmptyState` | `title`, `description`, `icon`, `actions` | |
| `ErrorState` | `title`, `description`, `detail`, `retryLabel`, `retrying`, `page` | `retry` |

**Botões** (`UButton`): principal é o padrão; secundário, `color="neutral" variant="outline"`; texto, `variant="ghost"`; apagar, `color="error" variant="outline"`; só ícone no topo, `size="xl"`.

## Lista com ficha ao lado

`compact` e a coluna de 330 px só valem acima de 1360 px; abaixo disso a ficha se posiciona sozinha.

```vue
<div :class="beside ? 'grid grid-cols-[minmax(0,1fr)_330px] gap-7 items-start' : ''">
  <GroupedTable :compact="beside" :selected="open ? row?.key : null" @select="…" />
  <DetailPanel v-model:open="open" class="desk:mt-7" … />
</div>
```

`const beside = computed(() => open.value && isDesk.value)`, com `useMediaQuery('(min-width: 1361px)')`.

## Carteira

- `useHoldings()` junta bolsa, renda fixa e fundos: `rows`, `groups`, `totals`, `problems`. O total é a soma das linhas, então fecha também quando uma parte falha.
- `/carteira?papel={código ou chave do fundo}` abre a ficha; `/carteira/taxas?papel=` corrige a taxa; `/carteira/lancar?tipo=renda-fixa` ou `fundo` lança à mão. O código é o mesmo `key` de `/wealth`.

## Avisos

`useNotifications()` devolve `source`, `groups` (`now`, `portfolio`, `press`), `unreadCount`, `markRead(chaves)` e `markAllRead()`. A busca acontece uma vez, no layout, e abre com a cópia do aparelho. O Início usa `useSeeNow()`, que junta `groups.now` às pendências do `/summary`, com `<NoticeItem look="now">`. A mudança de regra entra por `withRuleChange`; jornal traz `source_name` e abre em outra aba.
