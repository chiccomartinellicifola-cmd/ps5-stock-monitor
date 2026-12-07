# PS5 Stock Monitor — PlayStation Direct Italia

Controlla il catalogo ufficiale PS5 italiano e invia un messaggio Telegram quando rileva una console acquistabile a un prezzo non superiore a 750 €.

## Configurazione richiesta

Nel repository GitHub apri **Settings → Secrets and variables → Actions → New repository secret** e crea questi due segreti:

- `TELEGRAM_BOT_TOKEN`: token attivo del bot Telegram.
- `TELEGRAM_CHAT_ID`: ID della chat Telegram in cui ricevere le notifiche.

**Non inserire mai token o credenziali nel codice, nei messaggi di commit o in file del repository.** Se un token è stato condiviso in una chat o pubblicato per errore, revocalo con BotFather e genera un token nuovo prima di usarlo.

## Avvio

- Automatico: una volta al giorno tramite GitHub Actions.
- Manuale: scheda **Actions** → **PS5 availability monitor** → **Run workflow**.

Il controllo pianificato è alle 08:00 UTC: 09:00 in Italia durante l'ora solare e 10:00 durante l'ora legale. GitHub Actions usa UTC e non applica automaticamente il cambio d'ora italiano.

## Limiti

Il monitor controlla le pagine prodotto pubbliche di PlayStation Direct. Il sito può cambiare struttura o testi, quindi il parser potrebbe richiedere aggiornamenti. Invia un avviso solo se rileva indicatori positivi di disponibilità e un prezzo entro soglia; una notifica non garantisce che il prodotto sia ancora disponibile al checkout.
