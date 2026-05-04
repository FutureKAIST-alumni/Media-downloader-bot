def format_size(bytes_size: int) -> str:
    if not bytes_size:
        return "Unknown"
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.1f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.1f} TB"

def generate_progress_bar(percent: float) -> str:
    filled = int(percent / 10)
    return "▓" * filled + "░" * (10 - filled)
