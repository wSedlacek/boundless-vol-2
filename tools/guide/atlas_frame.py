"""Map orientation and portrait sizing shared by the guide exporters."""


def atlas_frame(width: int, height: int, *, min_width: int = 230, max_height: int = 720) -> tuple[str, str]:
    aspect = width / max(1, height)
    if aspect >= 3.2:
        return 'rs-body rs-body-wide rs-body-pano', ''
    if aspect >= 1.7:
        return 'rs-body rs-body-wide', ''
    if aspect >= 1.15:
        return 'rs-body rs-body-land', ''
    column = max(min_width, min(680, round(min(width, max_height * aspect)) + 4))
    return 'rs-body rs-body-port', f' style="--port-w:{column}px"'
