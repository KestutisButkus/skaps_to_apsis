from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import UserAttributeSimilarityValidator

class GroupBasedUserAttributeSimilarityValidator(UserAttributeSimilarityValidator):
    """
    Leidžia 'group_user' ir 'demo' grupės nariams turėti slaptažodį identišką username/email,
    kitiems taikoma standartinė Django logika.
    """

    def validate(self, password, user=None):
        # Jei vartotojas dar neišsaugotas (neturi pk), praleidžiam grupių tikrinimą
        if not user or not user.pk:
            return

        if user.groups.filter(name__in=["group_user", "demo"]).exists():
            return  # šioms grupėms praleidžiam tikrinimą

        super().validate(password, user)

    def get_help_text(self):
        return "Slaptažodžio panašumas į vartotojo atributus priklauso nuo grupės."


class GroupBasedPasswordValidator:
    def validate(self, password, user=None):
        # Jei vartotojas dar neišsaugotas (neturi pk), taikom default logiką
        if not user or not user.pk:
            if len(password) < 8:
                raise ValidationError("Slaptažodis turi būti bent 8 simbolių.")
            return

        if user.groups.filter(name__in=["group_user", "demo"]).exists():
            if len(password) < 4:
                raise ValidationError("Šiai grupei slaptažodis turi būti bent 4 simbolių.")
        else:
            if len(password) < 8:
                raise ValidationError("Slaptažodis turi būti bent 8 simbolių.")

    def get_help_text(self):
        return "Slaptažodžio ilgis priklauso nuo vartotojo grupės."