# wallsplit

Schneidet ein breites Bild für drei Monitore (Dell 23,8" + ROG PG279Q 27" + Dell 23,8") zu
und gibt drei fertige Wallpaper-Dateien aus. Berücksichtigt Monitorgrößen und Rahmenlücke.
Zusätzlich ein Single-Modus für beliebige Zielgrößen (z. B. iPhone).

## Installation
    pip install -r requirements.txt

## Benutzung
    python wallsplit.py panorama.jpg
    python wallsplit.py panorama.jpg --align bottom --zoom 1.3 --focus 0.4 0.5
    python wallsplit.py foto.jpg --mode single --size 1206x2622

Ausgabe: `<name>-links-1920x1080.png`, `<name>-mitte-2560x1440.png`, `<name>-rechts-1920x1080.png`

Optionen: `--zoom`, `--focus X Y`, `--align center|bottom|top`, `--gap CM`, `--out ORDNER`
Die Monitormaße stehen oben in `wallsplit.py` und lassen sich anpassen.

## Wallpaper setzen (Windows)
Einstellungen → Personalisierung → Hintergrund → je Monitor ein Bild, Anpassung „Füllen“.
