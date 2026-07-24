from __future__ import annotations

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.layout import Layout, LayoutField
from app.domain.enums import DataType, ParserType, SourceType
from app.domain.models import LayoutDefinition, LayoutFieldDefinition
from app.schemas.layout import LayoutCreate


class LayoutRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list(self, *, include_inactive: bool = False) -> list[Layout]:
        statement: Select[tuple[Layout]] = select(Layout).options(
            selectinload(Layout.fields)
        )
        if not include_inactive:
            statement = statement.where(Layout.active.is_(True))
        statement = statement.order_by(Layout.code)
        return list(self._session.scalars(statement).unique())

    def count_active(self) -> int:
        return int(
            self._session.scalar(
                select(func.count(Layout.id)).where(Layout.active.is_(True))
            )
            or 0
        )

    def get_by_code(self, code: str, *, include_inactive: bool = False) -> Layout | None:
        statement = (
            select(Layout)
            .options(selectinload(Layout.fields))
            .where(Layout.code == code.upper())
        )
        if not include_inactive:
            statement = statement.where(Layout.active.is_(True))
        return self._session.scalar(statement)

    def create(self, payload: LayoutCreate) -> Layout:
        layout = Layout(
            code=payload.code,
            name=payload.name,
            description=payload.description,
            version=1,
            parser_type=payload.parser_type.value,
            delimiter=payload.delimiter,
            parser_options=payload.parser_options,
            output_delimiter=payload.output_delimiter,
            output_encoding=payload.output_encoding,
            include_header=payload.include_header,
            skip_top_lines=payload.skip_top_lines,
            skip_bottom_lines=payload.skip_bottom_lines,
            ignore_blank_lines=payload.ignore_blank_lines,
            protect_csv_formula=payload.protect_csv_formula,
            deduplicate_by=payload.deduplicate_by,
            active=payload.active,
        )
        layout.fields = [self._field_from_payload(item) for item in payload.fields]
        self._session.add(layout)
        self._session.flush()
        return layout

    def update(self, layout: Layout, payload: LayoutCreate) -> Layout:
        layout.code = payload.code
        layout.name = payload.name
        layout.description = payload.description
        layout.version += 1
        layout.parser_type = payload.parser_type.value
        layout.delimiter = payload.delimiter
        layout.parser_options = payload.parser_options
        layout.output_delimiter = payload.output_delimiter
        layout.output_encoding = payload.output_encoding
        layout.include_header = payload.include_header
        layout.skip_top_lines = payload.skip_top_lines
        layout.skip_bottom_lines = payload.skip_bottom_lines
        layout.ignore_blank_lines = payload.ignore_blank_lines
        layout.protect_csv_formula = payload.protect_csv_formula
        layout.deduplicate_by = payload.deduplicate_by
        layout.active = payload.active
        layout.fields.clear()
        # Flush delete-orphans before inserting the replacement fields so the
        # unique (layout_id, order_index) constraint is never transiently violated.
        self._session.flush()
        layout.fields.extend(self._field_from_payload(item) for item in payload.fields)
        self._session.flush()
        return layout

    def deactivate(self, layout: Layout) -> None:
        layout.active = False
        layout.version += 1
        self._session.flush()

    def as_definition(self, layout: Layout) -> LayoutDefinition:
        return LayoutDefinition(
            id=layout.id,
            code=layout.code,
            name=layout.name,
            description=layout.description,
            version=layout.version,
            parser_type=ParserType(layout.parser_type),
            delimiter=layout.delimiter,
            parser_options=dict(layout.parser_options or {}),
            output_delimiter=layout.output_delimiter,
            output_encoding=layout.output_encoding,
            include_header=layout.include_header,
            skip_top_lines=layout.skip_top_lines,
            skip_bottom_lines=layout.skip_bottom_lines,
            ignore_blank_lines=layout.ignore_blank_lines,
            protect_csv_formula=layout.protect_csv_formula,
            deduplicate_by=tuple(layout.deduplicate_by or []),
            fields=tuple(
                LayoutFieldDefinition(
                    output_name=field.output_name,
                    order_index=field.order_index,
                    source_type=SourceType(field.source_type),
                    data_type=DataType(field.data_type),
                    required=field.required,
                    start_position=field.start_position,
                    end_position=field.end_position,
                    source_index=field.source_index,
                    fixed_value=field.fixed_value,
                    default_value=field.default_value,
                    max_length=field.max_length,
                    decimal_separator=field.decimal_separator,
                    thousands_separator=field.thousands_separator,
                    decimal_scale=field.decimal_scale,
                    date_input_format=field.date_input_format,
                    date_output_format=field.date_output_format,
                    transformations=tuple(field.transformations or []),
                    validation_rules=dict(field.validation_rules or {}),
                )
                for field in sorted(layout.fields, key=lambda item: item.order_index)
            ),
        )

    @staticmethod
    def _field_from_payload(payload: object) -> LayoutField:
        data = payload.model_dump(mode="json")  # type: ignore[attr-defined]
        data["source_type"] = str(data["source_type"])
        data["data_type"] = str(data["data_type"])
        return LayoutField(**data)
