from PIL import Image

# Open the background and overlay images
background = Image.open("static/images/hallticket.jpg")
overlay = Image.open("static/photo/S001.jpg")

# Resize the overlay if necessary
overlay = overlay.resize((100, 100)) # Example: resize to 100x100

# Ensure the overlay is in RGBA format to handle transparency
overlay = overlay.convert("RGBA")

# Create a copy of the background to paste the overlay onto
background_copy = background.copy()

# Calculate the position to paste the overlay (e.g., center)
position = (54,188)

# Paste the overlay onto the background
background_copy.paste(overlay, position, overlay)

# Save the result
background_copy.save("output.png")
