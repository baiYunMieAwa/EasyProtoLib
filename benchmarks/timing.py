from time import perf_counter
import unicodedata


def get_display_width(text: str) -> int:
    width = 0
    for char in text:
        if unicodedata.east_asian_width(char) in ('F', 'W', 'A'):
            width += 2
        else:
            width += 1
    return width


class Timing:
    def __init__(self, name="", number: int = 1):
        self.name = name
        self.number= number
        self.last = self.start = perf_counter()

    def add_part(self, name=""):
        now = perf_counter()
        time = now - self.last
        self.last = now
        unit, time = self.get_unit(time)
        if name == "":
            print(f"运行耗时 {time:.4}{unit}")
        else:
            print(f"{name} 运行耗时 {time:.4}{unit}")

    @staticmethod
    def get_unit(time):
        unit = "s"
        if time < 1:
            unit = "ms"
            time *= 1000
            if time < 1:
                unit = "μs"
                time *= 1000
                if time < 1:
                    unit = "ns"
                    time *= 1000
        return unit, time

    def __enter__(self):
        self.start = self.last = perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            return False
        now = perf_counter()
        time = now - self.start
        self.start = now
        unit, time = self.get_unit(time)
        if self.name == "":
            print(f"运行总耗时 {time:.4}{unit}")
        else:
            print(f"{self.name} 运行总耗时 {time:.4}{unit}")
        if self.number != 1:
            time /= self.number
            unit, time = self.get_unit(time)
            if self.name == "":
                print(f"运行平均耗时 {time:.4}{unit}")
            else:
                print(f"{self.name} 运行平均耗时 {time:.4}{unit}")
        return False


def next_part(file=None):
    print("\n---\n", file=file)


def title(text: str, file=None):
    text_length = get_display_width(text)
    width = 60
    print("=" * width, file=file)
    print(f"{' ' * ((width - text_length) >> 1)}{text}", file=file)
    print("=" * width, file=file)
    print(file=file)


# noinspection PyShadowingBuiltins
def inspect_data(data, _indent=0, _disable_ft=False, *, file=None):
    prefix = "\t" * _indent
    type_name = type(data).__name__
    if not _disable_ft:
        def p():
            print(prefix, end="", file=file)
    else:
        def p(): pass

    if isinstance(data, (list, tuple)):
        if data:
            if not isinstance(data[0], (dict, list, tuple, set)):
                p()
                print(f"{type_name}[{len(data)}: {type(data[0]).__name__}]", file=file)
            else:
                p()
                print(f"{type_name}[{len(data)}]", file=file)
                inspect_data(data[0], _indent + 1, file=file)
        else:
            p()
            print(f"{type_name}", file=file)

    elif isinstance(data, dict):
        if data:
            key, value = next(iter(data.items()))
            if len(data) == 1 and not isinstance(value, (dict, list, tuple, set)):
                p()
                print(f"{type_name}[{key}: {type(value).__name__}]", file=file)
            else:
                p()
                print(f"{type_name}[", file=file)
                for key, value in data.items():
                    print(f"{prefix}\t{key}: ", end="", file=file)
                    inspect_data(value, _indent + 1, True, file=file)
                print(f"{prefix}]", file=file)
        else:
            p()
            print(f"{type_name}", file=file)

    elif isinstance(data, set):
        if data:
            element = next(iter(data))
            if not isinstance(element, (dict, list, tuple, set)):
                p()
                print(f"{type_name}[{len(data)}: {type(element).__name__}]", file=file)
            else:
                p()
                print(f"{type_name}[{len(data)}]", file=file)
                inspect_data(element, _indent + 1, file=file)
        else:
            p()
            print(f"{type_name}", file=file)

    else:
        p()
        print(f"{type_name}", file=file)

    return type_name


__all__ = ["Timing", "next_part", "title", "inspect_data"]
