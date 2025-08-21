from django.core.management.base import BaseCommand
from users.models import Profile


class Command(BaseCommand):
	help = "Auto-assign providers (PHMs) to mothers without an assigned provider, based on area_code."

	def add_arguments(self, parser):
		parser.add_argument(
			"--dry-run",
			action="store_true",
			help="Show what would change without saving",
		)

	def handle(self, *args, **options):
		dry_run = options.get("dry_run", False)
		mothers = Profile.objects.select_related("user").filter(
			role=Profile.ROLE_MOTHER, assigned_provider__isnull=True, area_code__gt=""
		)
		updated = 0
		for profile in mothers:
			old_provider = profile.assigned_provider
			profile.auto_assign_provider()
			if dry_run:
				self.stdout.write(
					self.style.NOTICE(
						f"Would assign {profile.user.username} -> {getattr(profile.assigned_provider, 'username', 'None')}"
					)
				)
				# revert in dry run
				profile.assigned_provider = old_provider
			else:
				profile.save()
				updated += 1
		self.stdout.write(self.style.SUCCESS(f"Processed {mothers.count()} mothers; updated {updated}."))
