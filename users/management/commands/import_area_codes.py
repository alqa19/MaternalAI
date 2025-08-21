import csv
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from users.models import Profile


class Command(BaseCommand):
	help = "Import area codes for users from a CSV with columns: username,area_code. Optionally auto-assign providers."

	def add_arguments(self, parser):
		parser.add_argument("csv_path", help="Path to CSV file (columns: username,area_code)")
		parser.add_argument(
			"--auto-assign",
			action="store_true",
			help="Auto-assign providers after updating area codes",
		)

	def handle(self, *args, **options):
		csv_path = options["csv_path"]
		auto_assign = options.get("auto_assign", False)
		try:
			with open(csv_path, newline="", encoding="utf-8") as f:
				reader = csv.DictReader(f)
				if "username" not in reader.fieldnames or "area_code" not in reader.fieldnames:
					raise CommandError("CSV must include 'username' and 'area_code' headers")
				updated = 0
				for row in reader:
					username = row.get("username", "").strip()
					area_code = row.get("area_code", "").strip()
					if not username:
						self.stdout.write(self.style.WARNING("Skipping row with empty username"))
						continue
					try:
						user = User.objects.get(username=username)
					except User.DoesNotExist:
						self.stdout.write(self.style.WARNING(f"User not found: {username}"))
						continue
					profile = user.profile
					profile.area_code = area_code
					if auto_assign and profile.role == Profile.ROLE_MOTHER:
						profile.auto_assign_provider()
					profile.save()
					updated += 1
			self.stdout.write(self.style.SUCCESS(f"Updated {updated} profiles from {csv_path}"))
		except FileNotFoundError:
			raise CommandError(f"File not found: {csv_path}")
