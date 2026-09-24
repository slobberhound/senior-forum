from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from PIL import Image as PILImage

from misago.conf.models import Setting
from misago.icons.models import Icon
from misago.icons.admin.forms import (
    save_favicon,
    save_icon,
    validate_image_dimensions,
    FAVICON_MIN_SIZE,
    APPLE_TOUCH_MIN_SIZE,
)
from misago.core.validators import validate_image_square

ASSETS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "assets"

DEFAULT_LOGO = "logo.png"
DEFAULT_LOGO_SMALL = "logo_small.png"
DEFAULT_FAVICON = "favicon.png"
DEFAULT_APPLE_TOUCH_ICON = "apple_touch_icon.png"


class Command(BaseCommand):
    help = "Sets forum branding (name, logo images, favicon) from our own static assets"

    def add_arguments(self, parser):
        parser.add_argument("--name", type=str, help="Forum name")

        # nargs="?" + const lets the flag work two ways:
        #   --logo             -> uses the default filename below
        #   --logo my_logo.png -> uses the given filename
        # omitting the flag entirely skips that asset, same as before
        parser.add_argument(
            "--logo", nargs="?", const=DEFAULT_LOGO, default=None,
            help=f"Filename in assets/ (default: {DEFAULT_LOGO})",
        )
        parser.add_argument(
            "--logo-small", nargs="?", const=DEFAULT_LOGO_SMALL, default=None,
            help=f"Filename in assets/ (default: {DEFAULT_LOGO_SMALL})",
        )
        parser.add_argument(
            "--favicon", nargs="?", const=DEFAULT_FAVICON, default=None,
            help=f"Filename in assets/, square 48px+ (default: {DEFAULT_FAVICON})",
        )
        parser.add_argument(
            "--apple-touch-icon", nargs="?", const=DEFAULT_APPLE_TOUCH_ICON, default=None,
            help=f"Filename in assets/, square 180px+ (default: {DEFAULT_APPLE_TOUCH_ICON})",
        )

    def handle(self, *args, **options):
        if options.get("name"):
            self._set_text("forum_name", options["name"])

        if options.get("logo"):
            self._set_setting_image("logo", options["logo"])

        if options.get("logo_small"):
            self._set_setting_image("logo_small", options["logo_small"])

        if options.get("favicon"):
            self._set_favicon(options["favicon"])

        if options.get("apple_touch_icon"):
            self._set_apple_touch_icon(options["apple_touch_icon"])

        from django.core.cache import cache
        cache.clear()

    def _resolve(self, filename):
        path = ASSETS_DIR / filename
        if not path.exists():
            raise CommandError(f"Asset not found: {path}")
        return path

    def _set_text(self, key, value):
        setting = Setting.objects.get(setting=key)
        setting.dry_value = value
        setting.save()
        self.stdout.write(self.style.SUCCESS(f"{key} set to: {value}"))

    def _set_setting_image(self, key, filename):
        path = self._resolve(filename)
        width, height = PILImage.open(path).size

        setting = Setting.objects.get(setting=key)
        with open(path, "rb") as f:
            setting.image.save(filename, File(f), save=False)
        setting.image_width = width
        setting.image_height = height
        setting.save()
        self.stdout.write(self.style.SUCCESS(f"{key} image set from: {filename}"))

    def _validate_square_min_size(self, path, min_size, label):
        img = PILImage.open(path)
        validate_image_square(img)
        validate_image_dimensions(img, min_size)
        # Misago's own mime check relies on an uploaded file's .content_type,
        # which we don't have here since we're reading straight off disk —
        # PIL's detected format is the equivalent check for a local file.
        if img.format not in ("PNG", "JPEG", "GIF"):
            raise CommandError(
                f"{label} must be PNG, JPEG or GIF (got {img.format}): {path}"
            )

    def _set_favicon(self, filename):
        path = self._resolve(filename)
        self._validate_square_min_size(path, FAVICON_MIN_SIZE, "Favicon")

        for icon in Icon.objects.filter(type__in=Icon.FAVICON_TYPES):
            icon.delete()

        with open(path, "rb") as f:
            save_favicon(f)
        with open(path, "rb") as f:
            save_icon(f, (32, 32), Icon.TYPE_FAVICON_32)
        with open(path, "rb") as f:
            save_icon(f, (16, 16), Icon.TYPE_FAVICON_16)

        self.stdout.write(self.style.SUCCESS(f"Favicon set from: {filename}"))

    def _set_apple_touch_icon(self, filename):
        path = self._resolve(filename)
        self._validate_square_min_size(path, APPLE_TOUCH_MIN_SIZE, "Apple touch icon")

        for icon in Icon.objects.filter(type=Icon.TYPE_APPLE_TOUCH_ICON):
            icon.delete()

        with open(path, "rb") as f:
            save_icon(f, (180, 180), Icon.TYPE_APPLE_TOUCH_ICON)

        self.stdout.write(self.style.SUCCESS(f"Apple touch icon set from: {filename}"))