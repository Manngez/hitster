# Hitster Card Generator

Skapa utskrivbara musikkort från en Spotify-spellista. Programmet hämtar låtdata, skapar QR-koder och bygger en dubbelsidig PDF som kan skrivas ut och klippas till kort.

| Framsida | Baksida |
| --- | --- |
| ![Framsida](hitster_front.jpg) | ![Baksida](hitster_back.jpg) |

## Funktioner

- Tar emot Spotify-spellistans URL, URI eller ID.
- Hämtar alla låtar med automatisk sidindelning.
- Hoppar över lokala eller ogiltiga låtar.
- Tar bort dubbletter.
- Skapar QR-koder till Spotify.
- Skapar `hitster.pdf`, `overview.pdf` och `songs.json` i mappen `output`.
- Ger tydliga felmeddelanden vid saknade nycklar eller otillgänglig spellista.

## Krav

- Python 3.12 eller senare
- Poetry
- Ett Spotify Developer-konto med Client ID och Client Secret

## Installation

```bash
git clone https://github.com/Manngez/hitster.git
cd hitster
poetry install
```

Skapa miljövariabler från exemplet i `.env.example`.

Linux/macOS:

```bash
export CLIENT_ID="din_client_id"
export CLIENT_SECRET="din_client_secret"
export PLAYLIST_ID="din_spelliste_url_eller_id"
```

Windows PowerShell:

```powershell
$env:CLIENT_ID="din_client_id"
$env:CLIENT_SECRET="din_client_secret"
$env:PLAYLIST_ID="din_spelliste_url_eller_id"
```

## Körning

Med `PLAYLIST_ID`:

```bash
poetry run python main.py
```

Eller skicka spellistelänken direkt:

```bash
poetry run python main.py "https://open.spotify.com/playlist/EXEMPEL"
```

Valfri målmapp:

```bash
poetry run python main.py "SPELLISTA" --output-dir mina-kort
```

Resultaten sparas normalt i:

```text
output/
├── hitster.pdf
├── overview.pdf
├── songs.json
└── qr_codes/
```

## Utskrift

1. Öppna `output/hitster.pdf`.
2. Välj dubbelsidig utskrift.
3. Testa först ett ark för att kontrollera vändning och passning.
4. Klipp längs markeringarna.

## Anpassning

Ändra `hitster.typ` för att justera kortstorlek, antal rader och kolumner, marginaler och skärmarkeringar.

## Viktigt

Projektet är ett fristående verktyg för privata musikkort och är inte anslutet till Spotify eller Hitster. Följ respektive tjänsts villkor och använd materialet privat.
