Blue Frame OCR

Read one cropped image at a time. The reader runs offline. It uses the
included Blue Frame Study font directly, so you can leave it uninstalled.

Quick start on Windows

1. Extract the whole ZIP to a normal folder. Keep the files together.
2. Double-click "Read screenshot.cmd" and select the image, or drop
   one image onto the launcher. Keep the full letters inside the crop
   and leave out player controls and unrelated text.
3. Look beside the original for a UTF-8 text file ending in .ocr.txt.
   If a file already exists, the reader adds a number to the new name.
   The original image stays unchanged.

The Windows launcher uses the local Codex Python runtime if present.
Otherwise it uses Python on PATH. The launcher assumes a 32 px font,
which gives capitals about 24–25 px tall.

Command line

Use Python 3.10 or later with NumPy and Pillow. To install missing
packages in your own environment, run

    python -m pip install numpy Pillow

Run any of these commands from the extracted directory.

    python frame_reader.py "picture.png" --size 32
    python frame_reader.py "picture.png" -o "notes.txt"
    python frame_reader.py

The second command estimates the font size per line. The last opens
a file picker if Tk is available. If you enter an explicit output file,
it must be a new .txt file.

Reading the results

The included alphabet is A–Z, a–z, 0–9 and the symbols + / = -.
The reader estimates spaces and preserves line breaks. It prints
locations to check in the console, with line and column starting at 1.
A question mark indicates a very weak match. More subtle mistakes can
still occur without a warning. Verify visually when one character matters.

Use a uniform background and horizontal, separated letters. The reader
cannot reliably handle unrelated fonts, different type styles on one line,
overlays, or severe compression. It does not interpret the transcribed text.
The saved file is plain text. Keep it in a private local folder.
