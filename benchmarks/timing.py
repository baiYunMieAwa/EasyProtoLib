from time import perf_counter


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


def next_part():
    print("\n---\n")


__all__ = ["Timing", "next_part"]
