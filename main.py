import argparse
import calendar
import json
import logging
import os
import random
import shutil
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import matplotlib.pyplot as plt
import qrcode
import qrcode.image.svg
import spotipy
import typst
from matplotlib.backends.backend_pdf import PdfPages
from spotipy import SpotifyClientCredentials
from spotipy.exceptions import SpotifyException

LOGGER = logging.getLogger("hitster")
DEFAULT_OUTPUT_DIR = Path("output")
RANDOM_SEED = "hitster"


def get_env_var(key: str) -> str:
    value = os.getenv(key, "").strip()
    if not value:
        raise EnvironmentError(
            f"Miljövariabeln {key} saknas. Se .env.example och README.md."
        )
    return value


def extract_playlist_id(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Spellistans ID eller URL får inte vara tom.")

    if value.startswith("spotify:playlist:"):
        playlist_id = value.rsplit(":", 1)[-1]
    elif value.startswith(("http://", "https://")):
        parts = [part for part in urlparse(value).path.split("/") if part]
        try:
            playlist_id = parts[parts.index("playlist") + 1]
        except (ValueError, IndexError) as exc:
            raise ValueError("Spotify-länken ser inte ut som en spellistelänk.") from exc
    else:
        playlist_id = value

    playlist_id = playlist_id.split("?")[0].strip()
    if not playlist_id:
        raise ValueError("Kunde inte läsa spellistans ID.")
    return playlist_id


def resolve_date(date_str: str) -> tuple[str, str, str]:
    parts = date_str.split("-")
    year = parts[0] if parts else ""
    month = calendar.month_name[int(parts[1])] if len(parts) >= 2 else ""
    day = f"{int(parts[2])}." if len(parts) >= 3 else ""
    return day, month, year


def get_playlist_songs(sp: spotipy.Spotify, playlist_id: str) -> list[dict]:
    songs: list[dict] = []
    seen_ids: set[str] = set()
    results = sp.playlist_items(
        playlist_id,
        additional_types=("track",),
        fields=(
            "items(track(id,name,artists(name),album(release_date),"
            "external_urls(spotify),is_local)),next"
        ),
    )

    while results:
        for item in results.get("items", []):
            track = item.get("track")
            if not track or track.get("is_local"):
                continue

            track_id = track.get("id")
            release_date = track.get("album", {}).get("release_date", "")
            spotify_url = track.get("external_urls", {}).get("spotify")
            if not track_id or not release_date or not spotify_url or track_id in seen_ids:
                continue

            day, month, year = resolve_date(release_date)
            songs.append(
                {
                    "name": track.get("name", "Okänd låt"),
                    "artists": [
                        artist.get("name", "Okänd artist")
                        for artist in track.get("artists", [])
                    ],
                    "day": day,
                    "month": month,
                    "year": year,
                    "release_date": release_date,
                    "url": spotify_url,
                    "id": track_id,
                }
            )
            seen_ids.add(track_id)

        results = sp.next(results) if results.get("next") else None

    if not songs:
        raise ValueError(
            "Spellistan innehåller inga användbara Spotify-låtar. "
            "Kontrollera att den är publik och inte bara innehåller lokala filer."
        )

    random.Random(RANDOM_SEED).shuffle(songs)
    return songs


def generate_qr_codes(songs: list[dict], qr_dir: Path) -> None:
    if qr_dir.exists():
        shutil.rmtree(qr_dir)
    qr_dir.mkdir(parents=True)

    for song in songs:
        image = qrcode.make(
            song["url"], image_factory=qrcode.image.svg.SvgPathImage
        )
        image.save(qr_dir / f'{song["id"]}.svg')


def generate_overview_pdf(songs: list[dict], output_pdf: Path) -> None:
    year_counts = Counter(
        int(song["year"]) for song in songs if str(song.get("year", "")).isdigit()
    )
    if not year_counts:
        LOGGER.warning("Ingen giltig årtalsinformation hittades; hoppar över översikten.")
        return

    all_years = list(range(min(year_counts), max(year_counts) + 1))
    counts = [year_counts.get(year, 0) for year in all_years]

    figure = plt.figure(figsize=(11.7, 8.3))
    plt.bar(all_years, counts)
    plt.title("Låtar per utgivningsår")
    plt.xlabel("År")
    plt.ylabel("Antal låtar")
    plt.tight_layout()

    with PdfPages(output_pdf) as pdf:
        pdf.savefig(figure)
    plt.close(figure)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Skapa utskrivbara musikkort från en Spotify-spellista."
    )
    parser.add_argument(
        "playlist",
        nargs="?",
        help="Spotify-spellistans URL, URI eller ID. PLAYLIST_ID används annars.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Mapp för PDF, JSON och QR-koder (standard: output).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        playlist_id = extract_playlist_id(args.playlist or get_env_var("PLAYLIST_ID"))
        spotify = spotipy.Spotify(
            auth_manager=SpotifyClientCredentials(
                client_id=get_env_var("CLIENT_ID"),
                client_secret=get_env_var("CLIENT_SECRET"),
            ),
            requests_timeout=20,
            retries=3,
        )

        LOGGER.info("Hämtar låtar från Spotify")
        songs = get_playlist_songs(spotify, playlist_id)

        songs_path = output_dir / "songs.json"
        LOGGER.info("Sparar %s låtar i %s", len(songs), songs_path)
        songs_path.write_text(
            json.dumps(songs, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        qr_dir = output_dir / "qr_codes"
        LOGGER.info("Skapar QR-koder")
        generate_qr_codes(songs, qr_dir)

        LOGGER.info("Skapar kort-PDF")
        template_source = Path("hitster.typ").resolve()
        if not template_source.exists():
            raise FileNotFoundError("Filen hitster.typ saknas.")
        template_copy = output_dir / "hitster.typ"
        shutil.copy2(template_source, template_copy)
        try:
            typst.compile(
                str(template_copy),
                output=str(output_dir / "hitster.pdf"),
                root=str(output_dir),
            )
        finally:
            template_copy.unlink(missing_ok=True)

        LOGGER.info("Skapar årtalsöversikt")
        generate_overview_pdf(songs, output_dir / "overview.pdf")

        LOGGER.info("Klart: %s", output_dir)
        return 0
    except (EnvironmentError, ValueError, SpotifyException, OSError) as exc:
        LOGGER.error("%s", exc)
        return 1
    except Exception:
        LOGGER.exception("Ett oväntat fel inträffade.")
        return 1


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    sys.exit(main())
