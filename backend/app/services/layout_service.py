from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.db.models.layout import Layout
from app.db.repositories.layout_repository import LayoutRepository
from app.schemas.layout import (
    LayoutCloneRequest,
    LayoutCreate,
    LayoutFieldRead,
    LayoutRead,
    LayoutSummary,
)


class LayoutService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repository = LayoutRepository(session)

    def list(self, *, include_inactive: bool = False) -> list[LayoutSummary]:
        layouts = self._repository.list(include_inactive=include_inactive)
        return [self._to_summary(item) for item in layouts]

    def get(self, code: str, *, include_inactive: bool = False) -> LayoutRead:
        layout = self._repository.get_by_code(code, include_inactive=include_inactive)
        if layout is None:
            raise NotFoundError(f"Layout {code.upper()} não encontrado.")
        return self._to_read(layout)

    def create(self, payload: LayoutCreate) -> LayoutRead:
        if self._repository.get_by_code(payload.code, include_inactive=True):
            raise ConflictError(f"Já existe um layout com o código {payload.code}.")
        try:
            layout = self._repository.create(payload)
            self._session.commit()
            self._session.refresh(layout)
            return self._to_read(layout)
        except IntegrityError as exc:
            self._session.rollback()
            raise ConflictError("Não foi possível criar o layout por conflito de dados.") from exc

    def update(self, current_code: str, payload: LayoutCreate) -> LayoutRead:
        layout = self._repository.get_by_code(current_code, include_inactive=True)
        if layout is None:
            raise NotFoundError(f"Layout {current_code.upper()} não encontrado.")

        if payload.code != layout.code:
            existing = self._repository.get_by_code(payload.code, include_inactive=True)
            if existing and existing.id != layout.id:
                raise ConflictError(f"Já existe um layout com o código {payload.code}.")

        try:
            updated = self._repository.update(layout, payload)
            self._session.commit()
            refreshed = self._repository.get_by_code(updated.code, include_inactive=True)
            assert refreshed is not None
            return self._to_read(refreshed)
        except IntegrityError as exc:
            self._session.rollback()
            raise ConflictError(
                "Não foi possível atualizar o layout por conflito de dados."
            ) from exc

    def deactivate(self, code: str) -> None:
        layout = self._repository.get_by_code(code, include_inactive=True)
        if layout is None:
            raise NotFoundError(f"Layout {code.upper()} não encontrado.")
        self._repository.deactivate(layout)
        self._session.commit()

    def clone(self, source_code: str, payload: LayoutCloneRequest) -> LayoutRead:
        source = self._repository.get_by_code(source_code, include_inactive=True)
        if source is None:
            raise NotFoundError(f"Layout {source_code.upper()} não encontrado.")
        if self._repository.get_by_code(payload.new_code, include_inactive=True):
            raise ConflictError(f"Já existe um layout com o código {payload.new_code.upper()}.")

        definition = self._to_create_payload(source)
        definition.code = payload.new_code.upper()
        definition.name = payload.new_name.strip()
        definition.active = True
        return self.create(definition)

    @staticmethod
    def _to_summary(layout: Layout) -> LayoutSummary:
        return LayoutSummary(
            id=layout.id,
            code=layout.code,
            name=layout.name,
            description=layout.description,
            version=layout.version,
            parser_type=layout.parser_type,
            active=layout.active,
            field_count=len(layout.fields),
            updated_at=layout.updated_at.isoformat(),
        )

    @staticmethod
    def _to_read(layout: Layout) -> LayoutRead:
        return LayoutRead(
            id=layout.id,
            code=layout.code,
            name=layout.name,
            description=layout.description,
            version=layout.version,
            parser_type=layout.parser_type,
            delimiter=layout.delimiter,
            parser_options=layout.parser_options or {},
            output_delimiter=layout.output_delimiter,
            output_encoding=layout.output_encoding,
            include_header=layout.include_header,
            skip_top_lines=layout.skip_top_lines,
            skip_bottom_lines=layout.skip_bottom_lines,
            ignore_blank_lines=layout.ignore_blank_lines,
            protect_csv_formula=layout.protect_csv_formula,
            deduplicate_by=layout.deduplicate_by or [],
            active=layout.active,
            created_at=layout.created_at.isoformat(),
            updated_at=layout.updated_at.isoformat(),
            fields=[
                LayoutFieldRead.model_validate(field)
                for field in sorted(layout.fields, key=lambda item: item.order_index)
            ],
        )

    @staticmethod
    def _to_create_payload(layout: Layout) -> LayoutCreate:
        return LayoutCreate(
            code=layout.code,
            name=layout.name,
            description=layout.description,
            parser_type=layout.parser_type,
            delimiter=layout.delimiter,
            parser_options=layout.parser_options or {},
            output_delimiter=layout.output_delimiter,
            output_encoding=layout.output_encoding,
            include_header=layout.include_header,
            skip_top_lines=layout.skip_top_lines,
            skip_bottom_lines=layout.skip_bottom_lines,
            ignore_blank_lines=layout.ignore_blank_lines,
            protect_csv_formula=layout.protect_csv_formula,
            deduplicate_by=layout.deduplicate_by or [],
            active=layout.active,
            fields=[
                {
                    "output_name": field.output_name,
                    "order_index": field.order_index,
                    "source_type": field.source_type,
                    "data_type": field.data_type,
                    "required": field.required,
                    "start_position": field.start_position,
                    "end_position": field.end_position,
                    "source_index": field.source_index,
                    "fixed_value": field.fixed_value,
                    "default_value": field.default_value,
                    "max_length": field.max_length,
                    "decimal_separator": field.decimal_separator,
                    "thousands_separator": field.thousands_separator,
                    "decimal_scale": field.decimal_scale,
                    "date_input_format": field.date_input_format,
                    "date_output_format": field.date_output_format,
                    "transformations": field.transformations or [],
                    "validation_rules": field.validation_rules or {},
                }
                for field in sorted(layout.fields, key=lambda item: item.order_index)
            ],
        )
