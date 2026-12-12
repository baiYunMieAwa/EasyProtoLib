class MCID:
    def __init__(self, mcid: str):
        mcid = mcid.lower().split(":")
        if len(mcid) == 1:
            self.name = mcid[0]
            self.namespace = "minecraft"
        elif len(mcid) == 2:
            self.name = mcid[1]
            self.namespace = mcid[0]
        else:
            raise ValueError("MCID 有误")

    def get_id_only(self):
        return self.name

    def get_namespace_only(self):
        return self.namespace

    def get(self):
        return str(self)

    def __repr__(self):
        return str(self)

    def __str__(self):
        return f"{self.namespace}:{self.name}"

    def __eq__(self, other):
        return (
            (isinstance(other, str) and
                (other == self.name and self.namespace == "minecraft") or (other == f"{self.namespace}:{self.name}")
            ) or
            (isinstance(other, MCID) and
                other.name == self.name and other.namespace == self.namespace
            )
        )


__all__ = ["MCID"]
