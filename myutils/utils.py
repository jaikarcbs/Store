import math
import random


def random_string_generator(size, chars):
    return ''.join(random.choice(chars) for _ in range(size))


def unique_id_generator(instance, field, size, chars):
    uid = random_string_generator(size=size, chars=chars)

    Klass = instance.__class__

    qs_exists = Klass.objects.filter(**{field: uid}).exists()
    if qs_exists:
        return unique_id_generator(instance, field, size, chars=chars)
    return uid


def ceil_max(value, ten=False, hundred=False, thousand=False):
    if ten:
        return int(math.ceil(value / 10.0)) * 10
    if hundred:
        return int(math.ceil(value / 100.0)) * 100
    if thousand:
        return int(math.ceil(value / 1000.0)) * 1000

    return math.ceil(value)


def floor_max(value, ten=False, hundred=False, thousand=False):
    if ten:
        return int(math.floor(value / 10.0)) * 10
    if hundred:
        return int(math.floor(value / 100.0)) * 100
    if thousand:
        return int(math.floor(value / 1000.0)) * 1000

    return math.floor(value)
