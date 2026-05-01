from pathlib import Path
from PIL import Image, ImageFilter


def process_image(input_path: str, output_path: str, process_type: str = "edge_detect") -> str:
    """
    Edge detection processor with Pillow.
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with Image.open(input_path) as image:
        if process_type == "edge_detect":
            result = image.convert("L").filter(ImageFilter.FIND_EDGES)
        else:
            result = image
        result.save(output_path)
    return f"processed_with_{process_type}"
