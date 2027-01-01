class ModelProvider:
    name = "base"

    async def generate(self, messages, tools=None):
        raise NotImplementedError

    async def stream(self, messages):
        raise NotImplementedError

    def available(self) -> bool:
        return False
