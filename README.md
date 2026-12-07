# PS5 Stock Monitor 🇮🇹

Controlla il catalogo PlayStation Direct Italia e invia un messaggio Telegram quando rileva una nuova pagina prodotto PS5 acquistabile entro €750.

## Configurazione

1. Crea i repository secrets `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`.
2. In **Settings → Actions → General → Workflow permissions**, consenti **Read and write permissions** (serve per memorizzare gli articoli già notificati).
3. Apri **Actions → PS5 stock monitor → Run workflow** per il primo controllo manuale.
4. I controlli programmati sono configurati ogni 5 minuti.

## Note

- GitHub Actions non garantisce l'avvio esatto al minuto programmato: i workflow pianificati possono partire in ritardo.
- Il sito può cambiare struttura o limitare le richieste; un controllo fallito non equivale a indisponibilità.
- Il programma notifica solo quando trova indicatori positivi di acquisto e un prezzo rilevato entro €750. La verifica automatica non può garantire che il checkout sia completabile.
- Il prezzo viene interpretato automaticamente dal testo della pagina; controlla sempre il prezzo e la disponibilità sul sito ufficiale prima di acquistare.
