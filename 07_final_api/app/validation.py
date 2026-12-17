from typing import Annotated

from fastapi import Path, Query

RecordId = Annotated[int, Path(ge=1, le=9223372036854775807)]
FilterId = Annotated[int, Query(ge=1, le=9223372036854775807)]
Offset = Annotated[int, Query(ge=0, le=9223372036854775807)]
Limit = Annotated[int, Query(ge=1, le=100)]
