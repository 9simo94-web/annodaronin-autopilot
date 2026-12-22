# Anno da Ronin — autopilot Instagram (@annodaronin)

Pubblica da solo, a costo zero, con l'API ufficiale di Instagram:

| Slot (ora italiana) | Cosa | Da quando |
|---|---|---|
| 08:30 ogni giorno | Storia citazione | giorno 1 |
| 19:00 ogni giorno | Carosello "Giorno X/365" (6-7 slide, CTA *Commenta RONIN*) | giorno 1 |
| 12:30 lun/mer/ven | Reel 10 s (zoom lento + frase, audio ambient generato) | settimana 2 |
| 21:30 ogni giorno | Storia domanda | settimana 3 |

Il rodaggio parte dal primo post reale (campo `start` in `state.json`).

- Testi: Gemini (free tier) con testi di riserva. Immagini: `bank/` (stesso personaggio).
- Media ospitati su raw.githubusercontent.com (branch `media`, sovrascritto ogni volta).
- Secrets: `GEMINI_API_KEY`, `IG_TOKEN` (senza token il bot aspetta e non fa nulla), opzionali `IG_USER_ID`, `GH_PAT`.
- Test manuale: Actions → *Anno da Ronin autopilot* → Run workflow (dry run = solo anteprima negli artifact).
