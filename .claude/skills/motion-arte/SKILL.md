---
name: motion-arte
description: Transforma uma arte estática de evento (story/reels 1080x1920 com foto + textos) em motion de 15s para Reels/Stories — foto limpa em tela cheia, textos da arte reposicionados dentro da safe zone de Reels, CTA "Clique abaixo e reserve" com seta animada e música. Monta no Remotion antes de renderizar. Use quando o usuário mandar uma arte e pedir "faz um motion", "anima essa arte", "vídeo dessa arte", "motion com seta/CTA", "outro com a mesma configuração".
---

# Motion de arte de evento (Reels/Stories)

Pipeline validado com Fish Me (Open Caipirinha 23.12 e Summer Wine 26.12, dez/2026).

## Regras fixas (pedidas pelo Raul)

- **Arte em tela cheia.** Nunca reduzir a arte com bordas desfocadas; o Raul achou isso horroroso.
- **Logo de rodapé sai.** O logo do cliente no rodapé não entra no motion.
- **Safe zone de Reels** (1080x1920): todo texto, CTA e seta entre **y 220 e y 1500**, e **x < 960** (coluna de ícones). A seta, no ponto mais baixo do quique, termina antes de 1500.
- **CTA:** "CLIQUE ABAIXO E RESERVE". Nunca "link na bio", mesmo que a arte original traga esse texto.
- **Montar no Remotion e mostrar no Studio antes de renderizar.** Exceção: quando o pedido for "outro com a mesma configuração" de um modelo já aprovado, pode renderizar direto (mostrar um frame de conferência).
- **Música padrão:** se o usuário não disser outra, usar o início da música indicada (as músicas ficam em `~/Documents/Músicas/`), pulando o silêncio inicial (ver com `ffmpeg -af silencedetect`). Fade-in de 0,4s e fade-out de 1,8s.

## Onde fica cada coisa

- **Projeto Remotion:** `~/Documents/Edição de Vídeo/Projeto`
  - `src/MotionArte/MotionEvento.tsx`: componente genérico. Não mexer para uma peça específica.
  - `src/MotionArte/pecas/<cliente>-<evento>.ts`: config de cada peça. Registrar em `pecas/index.ts`.
  - `public/<cliente>/<evento>/`: `foto-limpa.jpg`, `txt-*.png`, `camadas.json`
  - `public/fishme/din-condensed.ttf`: fonte do CTA (DIN Condensed Bold).
- **Script de recorte:** `.claude/skills/motion-arte/scripts/extrair_camadas.py`
- **Python:** `~/.claude/skills/.venv-motion/bin/python` (Pillow + numpy). Se não existir: `python3 -m venv ~/.claude/skills/.venv-motion && ~/.claude/skills/.venv-motion/bin/pip install pillow numpy`
- **Saída:** `clientes/<cliente>/criativos/motion-<evento>-<DD-MM>.mp4`

## Passo a passo

### 1. Preparar a arte
Copiar a imagem anexada (o caminho vem na mensagem, em `/private/tmp/.../images/N.jpg`) para o scratchpad e conferir que é 1080x1920.

### 2. Foto limpa (sem textos)
Gerar uma versão da foto sem nenhum texto ou grafismo.

**Opção 1: Higgsfield** (1 crédito por imagem; gerar `count: 2` para ter escolha):
1. `media_upload`, depois `curl PUT`, depois `media_confirm`.
2. `generate_image` com `model: "auto"`, `use_case: "edit"`, `aspect_ratio: "9:16"`, `use_unlim: false`, `medias: [{value: <media_id>, role: "image_references"}]`.
3. No prompt, em inglês, listar **cada texto da arte literalmente** e pedir para manter a foto idêntica: mesmo enquadramento, mesmos rostos e roupas. Pedir também para reconstruir o que estava atrás dos textos.
4. `jobs_wait` e baixar os PNGs com curl.

**Opção 2: Gemini.** A skill nano-banana costuma estourar a cota grátis. Se tentar, usar `gemini --yolo --skip-trust`.

**Validar:** o `extrair_camadas.py` imprime o alinhamento, que precisa ficar < 8. Olhar a foto limpa: rostos iguais, nenhum resto de texto.

### 3. Mapear os elementos da arte
Ler a arte e anotar as caixas `[x0,y0,x1,y1]` de cada texto, com folga de ~5px. Para achar bordas exatas, varrer linhas e colunas com numpy, por exemplo a % de pixels pretos por linha para achar etiquetas.

Tipos de elemento:
- **texto** (título, horário, preço, "por pessoa", subtítulo): `cor: "auto"` ou RGB fixo. Branco: `[250,250,250]`.
- **texto sobre etiqueta** (data na pílula preta, faixa vermelha): elemento com `"fundo": [r,g,b]` da etiqueta, mais uma entrada em `pilulas` com a caixa e a cor da etiqueta.
- **linha** dourada: em `linhas`. Linhas finas de rodapé podem ser descartadas para ganhar espaço.
- Não mapear o CTA antigo ("reservas no link da bio") nem o logo de rodapé.

Escrever o `spec.json` (formato no cabeçalho do script) e rodar:
```bash
~/.claude/skills/.venv-motion/bin/python .claude/skills/motion-arte/scripts/extrair_camadas.py \
  --arte <arte.jpg> --limpa <foto-limpa.png> --spec <spec.json> \
  --out "$HOME/Documents/Edição de Vídeo/Projeto/public/<cliente>/<evento>"
```
Abrir `_previa-recortes.jpg`: só as letras, sem fundo vazando. Se vazar fundo, apertar a caixa ou fixar a cor.

### 4. Layout (config da peça)
Copiar `pecas/fishme-summer-wine.ts` como base. As posições `top` são em px na tela. O layout aprovado empilha tudo e termina a seta em ~1490:

| item | top (exemplo Summer Wine) | obs |
|---|---|---|
| etiqueta data | 900 | não cobrir rostos nem o logo impresso em produto |
| faixa (se houver) | +76 | |
| título | +73 | brilhos `[95, 240, 370]` |
| linha dourada | ~ título + altura + 20 | |
| horário / preço | ~ linha + 40 | preço com `dx: 55` (sai da coluna de ícones) |
| "por pessoa" | preço + 90 | `dx: 55` |
| subtítulo | ~ +42 | |
| CTA | ~ +42 | `ctaTop` |
| seta | CTA + 52 | `setaTop` ≤ 1430 |

- O `inicio` (frame de entrada) é escalonado de 4 a 8 frames entre os itens. O CTA e a seta entram sozinhos, depois do último item.
- Se a arte tiver menos elementos (sem faixa), descer o bloco: o topo da etiqueta pode ir até ~950.
- `corCta`: o dourado da arte (vem em `camadas.json`, na cor da data).

### 5. Conferir no Remotion
1. Registrar em `pecas/index.ts`.
2. Rodar `npx tsc --noEmit`.
3. Renderizar stills com guias, por exemplo `npx remotion still <id> out.png --frame=200` (as guias vêm ligadas por padrão).
4. Olhar a imagem: nada importante nas faixas vermelhas e nenhum texto em cima de rosto.
5. Abrir o Studio em background (`npx remotion studio --port 3005 --no-open`) e passar ao usuário o link `http://localhost:3005/<id>`.

### 6. Renderizar (após aprovação)
```bash
cd "$HOME/Documents/Edição de Vídeo/Projeto" && npx remotion render <id> "<saída.mp4>" \
  --props='{"guiaReels":false,"cta":"CLIQUE ABAIXO E RESERVE"}' --codec=h264 --crf=17 --overwrite
```
Conferir:
- `ffprobe`: 1080x1920, 15s, faixa de áudio presente.
- `volumedetect`: o max_volume não pode ser -91 dB, que significa áudio mudo.
- Um frame em ~9s.

Depois, parar o Studio que você abriu.

### 7. Legenda (se pedirem)
Seguir o `tom-de-voz.md` do cliente.
- **CTA da legenda:** "Clique abaixo e reserve".
- **Estrutura:** gancho curto, descrição do evento, bloco com 📅 data, horário e 💰 preço, CTA.
- **Datas:** só citar as que estão na arte. Não escrever "vem hoje" sem confirmar.
