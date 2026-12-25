# wallpapercut

Wallpaper-Zuschnitt für drei Monitore (Dell 23,8" + ROG PG279Q 27" + Dell 23,8") und
andere Geräte. Bild laden, Ausschnitt verschieben und zoomen, fertige Dateien speichern.
Monitorgrößen und Rahmenlücken werden berücksichtigt.

## Mit Fenster (empfohlen)
1. Repo als ZIP laden: grüner Button **Code → Download ZIP**, entpacken.
2. **Start.bat** doppelklicken. Beim ersten Start wird Pillow automatisch installiert.
3. Bild öffnen, Ausschnitt einstellen, **Speichern …**

Voraussetzung: Python (python.org, beim Installieren „Add Python to PATH“ anhaken).

## Ohne Fenster (Kommandozeile)
    pip install -r requirements.txt
    python wallsplit.py panorama.jpg
    python wallsplit.py panorama.jpg --align bottom --zoom 1.3 --focus 0.4 0.5
    python wallsplit.py foto.jpg --mode single --size 1206x2622

## Wallpaper setzen (Windows)
Einstellungen → Personalisierung → Hintergrund → Durchsuchen. Rechtsklick auf das
Vorschaubild → „Für Monitor X festlegen“, Anpassung „Ausfüllen“.

Monitormaße stehen oben in `wallsplit_gui.pyw` und `wallsplit.py` und lassen sich anpassen.
