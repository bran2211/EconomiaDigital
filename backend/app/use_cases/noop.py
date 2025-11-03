class NoopUseCase:
    async def execute(self) -> dict[str, str]:
        return {"message": "noop use case executed"}