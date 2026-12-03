# BMS46 Q28G — cercetare pentru colaborare

Repository pentru firmware-ul **01119700F000Q28G**: analiză Ghidra, definiții
TunerPro, cercetări de diagnoză și surse pentru citirea/programarea pe banc.
Contribuțiile comunității și licențele sunt explicate în [NOTICE.md](NOTICE.md).

## Actualizare — 3 decembrie 2026

- [Situația completă](docs/UPDATE_2026-12-03.md): amestec, lambda, adaptări,
  SAP, termostat și VMAX, cu rezultatele și limitele fiecărei verificări.
- [Materialele de banc](materials/bench-lab/README.md): surse C#, teste offline,
  citiri parțiale/full, scrieri parțiale normal/fast și capturile scrierilor full.
- [Ultimul program Ghidra cumulativ](materials/ghidra/Q28G_SAP_channel_events_annotated.gzf):
  758 de funcții și comentariile acumulate, fără schimbarea firmware-ului original.
- [XDF-uri Galletto și QuickFlash, full/parțial](research/thermostat-vmax/multiformat-xdf.md).
- [Arhiva v0.3.0](https://github.com/ady-zaporojanu/BMS46-Q28G-Research/releases/tag/v0.3.0)
  include repository-ul actual și materialele sale, cu verificare SHA-256.

Scrierile parțiale proprii au verificări prin recitire pe configurația de referință.
Pentru scrierile full avem observații și capturi QuickFlash, **nu un writer full
propriu validat și nici recitire independentă după aceste probe full**.
Identificatorii personali din noile dovezi sunt înlocuiți cu valori sintetice.
Fișierele BIN folosite în testele offline nu trebuie scrise pe ECU.

## Cum începi

1. Citește [README în engleză](README.md) și [pornirea rapidă](docs/QUICKSTART.md).
2. Deschide [colecția de materiale](materials/README.md) și alege BIN/XDF-ul potrivit.
3. Pentru analiza actuală, importă ultimul `.gzf` în Ghidra cu extensia CPU32_STATUS_V2.
4. Rulează `python tools/validate.py`, `python tools/validate_bench_publication.py`
   și `python -m unittest discover -s tests -p "test_*.py"`.
5. Lucrează într-un branch și trimite un pull request cu dovezi și explicații;
   vezi [CONTRIBUTING.md](CONTRIBUTING.md).

Verificările de publicare au trecut: 16 teste Python și 2.399 de verificări C#
offline. Nu s-a conectat un ECU pentru aceste verificări. Rapoartele testelor native
mai vechi sunt păstrate, cu limitele lor; nu reprezintă validare fizică a motorului.

Fișierele text `annotations/q28g/` rămân baza inițială de reconstrucție
(756 de funcții, 4.523 de comentarii). Constatările ulterioare sunt în programele
Ghidra cumulative și în rapoarte; cele două versiuni nu trebuie confundate.

[Colecția istorică v0.2.0](https://github.com/ady-zaporojanu/BMS46-Q28G-Research/releases/tag/v0.2.0)
rămâne disponibilă separat, inclusiv proiectul inițial `.gpr`/`.rep`.
[Istoricul cercetării](docs/RESEARCH_HISTORY.ro.md) păstrează etapele anterioare.
Licența surselor noastre nu acordă drepturi asupra firmware-urilor sau materialelor terțe.
