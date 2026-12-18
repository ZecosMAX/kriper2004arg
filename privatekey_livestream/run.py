import sys

from processing import enqueue
from frame_reader import read_image
import queue
import threading, time

try:
    import numpy as np
    from PIL import Image, ImageFont, ImageGrab
except ImportError:
    sys.exit("Install the two dependencies with: python -m pip install numpy Pillow")
    pass

# magic numbers for my screen
screen_x, screen_y = 277 - 2560, 210 # Position of the screenshot area
screen_w, screen_h = 1312, 982 # Width and height of the screenshot area

# event = new key
event_detection_start_x, event_detection_start_y = 0.26829268292, 0.8482688391 # Position of the event detection area
event_detection_width, event_detection_height = 0.46493902439, 0.06109979633 # Width and height of the event detection area

def append_line(path, text, ensure_newline=True):
    if ensure_newline and not text.endswith("\n"):
        text += "\n"
    with open(path, "a", encoding="utf-8") as f:
        f.write(text)

def detect_event():
    # Capture the event detection area
    im = ImageGrab.grab(bbox=(screen_x + int(event_detection_start_x * screen_w),
                               screen_y + int(event_detection_start_y * screen_h),
                               screen_x + int((event_detection_start_x + event_detection_width) * screen_w),
                               screen_y + int((event_detection_start_y + event_detection_height) * screen_h)),
                        all_screens=True)
    # Convert to grayscale and check if the area is not empty (i.e., an event is detected)
    if np.array(im.convert("L")).max() > 200:  # Adjust threshold as needed
        return True  # Exit the loop after processing the event
    else:
        return False  # No event detected
    pass

def starts_with_4_digits(s: str) -> bool:
    return len(s) >= 4 and s[:4].isascii() and s[:4].isdigit()

def first_4_digits_as_int(s: str) -> int:
    return int(s[:4])

def process_item_number() -> int:
    im = ImageGrab.grab(bbox=(screen_x, screen_y, screen_x + screen_w, screen_y + screen_h), all_screens=True)
    numbers = []
    for size in map(lambda x: x/10.0, range(1440, 1800, 30)):
        lines, locations = read_image(size, im)
        if starts_with_4_digits(lines[0]):
            numbers.append(first_4_digits_as_int(lines[0]))
        # If last 3 are agreeing, return that number
        if len(numbers) >= 3 and numbers[-1] == numbers[-2] == numbers[-3]:
            number = numbers[-1]
            return number
    return -1  # Return -1 if no valid number was detected

def process_item_data(event_number: int) -> str:
    im = ImageGrab.grab(bbox=(screen_x, screen_y, screen_x + screen_w, screen_y + screen_h), all_screens=True)

    # Save the screenshot
    enqueue(
        lambda: im.copy().save(f"data\\screenshots\\key_{event_number}.png"), 
        lambda result, error: None)

    lines, locations = read_image(32, im)
    line = "".join(lines[1:-1])

    append_line(f"data\\keys.csv", f"{event_number};{line}", ensure_newline=True)  # Save the detected lines to a text file

    return line  # Return the detected lines if valid data was found

def main():
    prev_event = False
    curr_event = False

    event_number = -1  # Initialize event_number to -1 to indicate no valid number detected yet

    while True:
        curr_event = detect_event()

        if not curr_event and not prev_event:
            curr_event_number = process_item_number()
            if curr_event_number != -1 and curr_event_number != event_number:
                event_number = curr_event_number
                print("Event number:", event_number)

        if curr_event and prev_event and event_number != -1:
            line = process_item_data(event_number)
            print("Event data:", line)
            event_number = -1  # Reset event_number after processing the data

        prev_event = curr_event
        time.sleep(0.1)

    pass

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as err:
        sys.exit(f"Could not read the screenshot or save the text: {err}")