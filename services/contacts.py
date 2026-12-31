"""
Contact Book
"""

import re
import threading

from ai.tools import ToolError
from services.storage import read_list, write_list


EMAIL = re.compile(r"[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+")


def clean_phone(phone, country_code=""):
    """Turn a phone number into international digits, or raise ToolError."""

    text = str(phone).strip()
    digits = re.sub(r"\D", "", text)

    if text.startswith("00"):
        digits = digits[2:]

    elif digits.startswith("0") and not text.startswith("+"):

        if not country_code:
            raise ToolError(
                f"{phone} has no country code. Ask for the full number, like +880..."
            )

        digits = country_code + digits[1:]

    if not 8 <= len(digits) <= 15:
        raise ToolError(f"{phone} is not a valid phone number.")

    return digits


def match_name(name, people):
    """
    Pick the people a spoken name refers to: exact matches if there are any,
    otherwise everyone whose name contains it as whole words.
    """

    wanted = name.casefold().strip()

    if not wanted:
        return []

    exact = [person for person in people if person["name"].casefold() == wanted]

    if exact:
        return exact

    pattern = re.compile(rf"(?<!\w){re.escape(wanted)}(?!\w)")

    return [person for person in people if pattern.search(person["name"].casefold())]


class ContactBook:

    def __init__(self, file_path, country_code=""):

        self.file_path = file_path
        self.country_code = country_code
        self.lock = threading.Lock()

    # -----------------------------------------

    def all(self):

        with self.lock:
            return read_list(self.file_path)

    # -----------------------------------------

    def find(self, name, field):
        """Return the one contact called name that has the field, or None."""

        found = [person for person in match_name(name, self.all()) if person.get(field)]

        if len(found) > 1:
            options = ", ".join(f"{p['name']} ({p[field]})" for p in found)
            raise ToolError(f"Several contacts match {name}: {options}. Ask which one.")

        return found[0] if found else None

    # -----------------------------------------

    def email_for(self, who):

        if EMAIL.fullmatch(who.strip()):
            return who.strip()

        person = self.find(who, "email")

        if person is None:
            raise ToolError(f"I have no email address for {who}. Ask the user for it.")

        return person["email"]

    # -----------------------------------------

    def save(self, name, email="", phone=""):

        name = name.strip()
        email = email.strip()

        if email and not EMAIL.fullmatch(email):
            raise ToolError(f"{email} is not a valid email address.")

        if phone:
            phone = clean_phone(phone, self.country_code)

        if not (email or phone):
            raise ToolError("An email address or a phone number is needed.")

        with self.lock:

            people = read_list(self.file_path)

            for person in people:
                if person["name"].casefold() == name.casefold():
                    break
            else:
                person = {"name": name, "email": "", "phone": ""}
                people.append(person)

            person["email"] = email or person["email"]
            person["phone"] = phone or person["phone"]

            write_list(self.file_path, people)

        return f"Saved {name}."
