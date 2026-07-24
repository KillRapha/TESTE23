from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Boolean, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


def new_uuid() -> str:
    return str(uuid.uuid4())


class Layout(TimestampMixin, Base):
    __tablename__ = "layouts"
    __table_args__ = (
        Index("ix_layouts_active_code", "active", "code"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    parser_type: Mapped[str] = mapped_column(String(30), nullable=False)
    delimiter: Mapped[str | None] = mapped_column(String(10), nullable=True)
    parser_options: Mapped[dict[str, Any]] = mapped_column(
        JSON, default=dict, nullable=False
    )
    output_delimiter: Mapped[str] = mapped_column(String(4), default=";", nullable=False)
    output_encoding: Mapped[str] = mapped_column(
        String(40), default="utf-8-sig", nullable=False
    )
    include_header: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    skip_top_lines: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    skip_bottom_lines: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ignore_blank_lines: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    protect_csv_formula: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    deduplicate_by: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    fields: Mapped[list["LayoutField"]] = relationship(
        back_populates="layout",
        cascade="all, delete-orphan",
        order_by="LayoutField.order_index",
        lazy="selectin",
    )


class LayoutField(TimestampMixin, Base):
    __tablename__ = "layout_fields"
    __table_args__ = (
        Index("ix_layout_fields_layout_order", "layout_id", "order_index", unique=True),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    layout_id: Mapped[str] = mapped_column(
        ForeignKey("layouts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    output_name: Mapped[str] = mapped_column(String(120), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    source_type: Mapped[str] = mapped_column(String(20), nullable=False)
    data_type: Mapped[str] = mapped_column(String(20), default="text", nullable=False)
    required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    start_position: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_position: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fixed_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    default_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    max_length: Mapped[int | None] = mapped_column(Integer, nullable=True)
    decimal_separator: Mapped[str] = mapped_column(String(2), default=",", nullable=False)
    thousands_separator: Mapped[str | None] = mapped_column(String(2), nullable=True)
    decimal_scale: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    date_input_format: Mapped[str | None] = mapped_column(String(50), nullable=True)
    date_output_format: Mapped[str] = mapped_column(
        String(50), default="%Y-%m-%d", nullable=False
    )
    transformations: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    validation_rules: Mapped[dict[str, Any]] = mapped_column(
        JSON, default=dict, nullable=False
    )

    layout: Mapped[Layout] = relationship(back_populates="fields")
