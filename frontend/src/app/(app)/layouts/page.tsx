"use client";

import {
  ChangeEvent,
  FormEvent,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import {
  CopyIcon,
  EditIcon,
  LayoutIcon,
  PlusIcon,
  RefreshIcon,
  TrashIcon,
  UploadIcon,
} from "@/components/icons";

import {
  LayoutEditor,
  createBlankLayout,
} from "@/components/layouts/layout-editor";

import {
  EmptyState,
  PageHeader,
  Skeleton,
} from "@/components/ui";

import { useToast } from "@/components/toast-provider";
import { ApiError, apiFetch } from "@/lib/api";
import { formatDate } from "@/lib/format";

import type {
  DataType,
  LayoutDefinition,
  LayoutField,
  LayoutSummary,
  ParserType,
  SourceType,
} from "@/types/api";

const MAX_JSON_SIZE_BYTES = 2 * 1024 * 1024;

const VALID_PARSER_TYPES: ParserType[] = [
  "fixed_width",
  "multi_space",
  "delimiter",
];

const VALID_SOURCE_TYPES: SourceType[] = [
  "position",
  "index",
  "fixed",
];

const VALID_DATA_TYPES: DataType[] = [
  "text",
  "integer",
  "decimal",
  "date",
  "boolean",
];

export default function LayoutsPage() {
  const { showToast } = useToast();

  const jsonInputRef = useRef<HTMLInputElement>(null);

  const [layouts, setLayouts] = useState<LayoutSummary[]>([]);
  const [includeInactive, setIncludeInactive] = useState(true);

  const [editor, setEditor] =
    useState<LayoutDefinition | null>(null);

  const [originalCode, setOriginalCode] =
    useState<string | null>(null);

  const [cloneSource, setCloneSource] =
    useState<LayoutSummary | null>(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [importingJson, setImportingJson] = useState(false);

  const [error, setError] =
    useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const result = await apiFetch<LayoutSummary[]>(
        `/layouts?include_inactive=${includeInactive}`,
      );

      setLayouts(result);
    } catch (exception) {
      setError(
        exception instanceof ApiError
          ? exception.message
          : "Não foi possível carregar os layouts.",
      );
    } finally {
      setLoading(false);
    }
  }, [includeInactive]);

  useEffect(() => {
    void load();
  }, [load]);

  async function openEditor(code: string) {
    setError(null);

    try {
      const layout = await apiFetch<LayoutDefinition>(
        `/layouts/${encodeURIComponent(code)}`,
      );

      setEditor(layout);
      setOriginalCode(code);

      window.scrollTo({
        top: 0,
        behavior: "smooth",
      });
    } catch (exception) {
      showToast(
        exception instanceof ApiError
          ? exception.message
          : "Falha ao abrir o layout.",
        "error",
      );
    }
  }

  async function saveLayout(layout: LayoutDefinition) {
    setSaving(true);

    try {
      const payload = serializeLayout(layout);

      const saved = originalCode
        ? await apiFetch<LayoutDefinition>(
            `/layouts/${encodeURIComponent(originalCode)}`,
            {
              method: "PUT",
              headers: {
                "Content-Type": "application/json",
              },
              body: JSON.stringify(payload),
            },
          )
        : await apiFetch<LayoutDefinition>(
            "/layouts",
            {
              method: "POST",
              headers: {
                "Content-Type": "application/json",
              },
              body: JSON.stringify(payload),
            },
          );

      showToast(
        `Layout ${saved.code} salvo na versão ${saved.version}.`,
        "success",
      );

      setEditor(null);
      setOriginalCode(null);

      await load();
    } catch (exception) {
      const message =
        exception instanceof ApiError
          ? exception.message
          : "Não foi possível salvar o layout.";

      showToast(message, "error");
    } finally {
      setSaving(false);
    }
  }

  async function deactivate(layout: LayoutSummary) {
    const confirmed = window.confirm(
      `Desativar o layout ${layout.code}? ` +
        "Ele deixará de aparecer em novas importações.",
    );

    if (!confirmed) {
      return;
    }

    try {
      await apiFetch<{ message: string }>(
        `/layouts/${encodeURIComponent(layout.code)}`,
        {
          method: "DELETE",
        },
      );

      showToast(
        `Layout ${layout.code} desativado.`,
        "success",
      );

      await load();
    } catch (exception) {
      showToast(
        exception instanceof ApiError
          ? exception.message
          : "Não foi possível desativar.",
        "error",
      );
    }
  }

  async function cloneLayout(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    if (!cloneSource) {
      return;
    }

    const data = new FormData(event.currentTarget);

    const newCode = String(
      data.get("new_code") || "",
    )
      .trim()
      .toUpperCase();

    const newName = String(
      data.get("new_name") || "",
    ).trim();

    if (!newCode || !newName) {
      return;
    }

    setSaving(true);

    try {
      const cloned = await apiFetch<LayoutDefinition>(
        `/layouts/${encodeURIComponent(
          cloneSource.code,
        )}/clone`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            new_code: newCode,
            new_name: newName,
          }),
        },
      );

      setCloneSource(null);

      showToast(
        `Cópia ${cloned.code} criada.`,
        "success",
      );

      await load();
      await openEditor(cloned.code);
    } catch (exception) {
      showToast(
        exception instanceof ApiError
          ? exception.message
          : "Não foi possível duplicar.",
        "error",
      );
    } finally {
      setSaving(false);
    }
  }

  function openJsonSelector() {
    jsonInputRef.current?.click();
  }

  async function importLayoutJson(
    event: ChangeEvent<HTMLInputElement>,
  ) {
    const file = event.target.files?.[0];

    event.target.value = "";

    if (!file) {
      return;
    }

    if (
      !file.name.toLowerCase().endsWith(".json") &&
      file.type !== "application/json"
    ) {
      showToast(
        "Selecione um arquivo com extensão .json.",
        "error",
      );
      return;
    }

    if (file.size > MAX_JSON_SIZE_BYTES) {
      showToast(
        "O arquivo JSON pode ter no máximo 2 MB.",
        "error",
      );
      return;
    }

    setImportingJson(true);

    try {
      const content = await file.text();

      let parsed: unknown;

      try {
        parsed = JSON.parse(content);
      } catch {
        throw new Error(
          "O arquivo não contém um JSON válido.",
        );
      }

      const importedLayout =
        normalizeImportedLayout(parsed);

      validateImportedLayout(importedLayout);

      const payload = serializeLayout(importedLayout);

      const existingLayout = layouts.find(
        (layout) =>
          layout.code.toUpperCase() ===
          importedLayout.code.toUpperCase(),
      );

      let saved: LayoutDefinition;

      if (existingLayout) {
        const confirmed = window.confirm(
          `O layout ${importedLayout.code} já existe.\n\n` +
            "Deseja substituir a configuração atual " +
            "pela configuração do arquivo JSON?\n\n" +
            "Uma nova versão do layout será criada.",
        );

        if (!confirmed) {
          showToast(
            "Importação cancelada. Nenhuma alteração foi realizada.",
            "info",
          );
          return;
        }

        saved = await apiFetch<LayoutDefinition>(
          `/layouts/${encodeURIComponent(
            existingLayout.code,
          )}`,
          {
            method: "PUT",
            headers: {
              "Content-Type": "application/json",
            },
            body: JSON.stringify(payload),
          },
        );
      } else {
        saved = await apiFetch<LayoutDefinition>(
          "/layouts",
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
            },
            body: JSON.stringify(payload),
          },
        );
      }

      showToast(
        existingLayout
          ? `Layout ${saved.code} atualizado pelo JSON. Versão ${saved.version}.`
          : `Layout ${saved.code} importado com sucesso.`,
        "success",
      );

      await load();
    } catch (exception) {
      const message =
        exception instanceof ApiError
          ? exception.message
          : exception instanceof Error
            ? exception.message
            : "Não foi possível importar o layout.";

      showToast(message, "error");
    } finally {
      setImportingJson(false);
    }
  }

  if (editor) {
    return (
      <LayoutEditor
        initial={editor}
        onCancel={() => {
          setEditor(null);
          setOriginalCode(null);
        }}
        onSave={saveLayout}
        saving={saving}
      />
    );
  }

  return (
    <>
      <input
        ref={jsonInputRef}
        accept=".json,application/json"
        aria-hidden="true"
        onChange={(event) =>
          void importLayoutJson(event)
        }
        style={{ display: "none" }}
        type="file"
      />

      <PageHeader
        eyebrow="Configuração"
        title="Layouts de importação"
        description={
          "Defina como cada tipo de TXT será lido, " +
          "validado e transformado em CSV."
        }
        actions={
          <div className="page-action-group">
            <button
              className="button button-secondary"
              disabled={importingJson}
              onClick={() => void load()}
              type="button"
            >
              <RefreshIcon size={17} />
              Atualizar
            </button>

            <button
              className="button button-secondary"
              disabled={importingJson || saving}
              onClick={openJsonSelector}
              type="button"
            >
              <UploadIcon size={17} />

              {importingJson
                ? "Importando…"
                : "Importar JSON"}
            </button>

            <button
              className="button button-primary"
              disabled={importingJson}
              onClick={() => {
                setEditor(createBlankLayout());
                setOriginalCode(null);
              }}
              type="button"
            >
              <PlusIcon size={17} />
              Novo layout
            </button>
          </div>
        }
      />

      <div className="layout-page-toolbar">
        <div className="info-strip">
          <LayoutIcon size={19} />

          <span>
            <strong>
              Layouts são versionados automaticamente.
            </strong>{" "}
            Ao editar ou importar um JSON com código
            existente, o histórico antigo mantém a versão
            utilizada anteriormente.
          </span>
        </div>

        <label className="inline-check">
          <input
            checked={includeInactive}
            onChange={(event) =>
              setIncludeInactive(event.target.checked)
            }
            type="checkbox"
          />

          Mostrar inativos
        </label>
      </div>

      {error && (
        <div
          className="alert alert-error"
          role="alert"
        >
          <div>
            <strong>
              Falha ao carregar layouts
            </strong>

            <span>{error}</span>
          </div>
        </div>
      )}

      {loading ? (
        <div className="layout-cards-grid">
          <Skeleton className="layout-card-skeleton" />
          <Skeleton className="layout-card-skeleton" />
          <Skeleton className="layout-card-skeleton" />
        </div>
      ) : layouts.length ? (
        <div className="layout-cards-grid">
          {layouts.map((layout) => (
            <article
              className={`layout-card ${
                layout.active ? "" : "is-inactive"
              }`}
              key={layout.id}
            >
              <div className="layout-card-top">
                <span className="layout-card-code">
                  {layout.code}
                </span>

                <span
                  className={`active-badge ${
                    layout.active
                      ? "active"
                      : "inactive"
                  }`}
                >
                  {layout.active
                    ? "Ativo"
                    : "Inativo"}
                </span>
              </div>

              <h2>{layout.name}</h2>

              <p>
                {layout.description ||
                  "Sem descrição cadastrada."}
              </p>

              <dl>
                <div>
                  <dt>Leitura</dt>
                  <dd>
                    {parserLabel(
                      layout.parser_type,
                    )}
                  </dd>
                </div>

                <div>
                  <dt>Campos</dt>
                  <dd>{layout.field_count}</dd>
                </div>

                <div>
                  <dt>Versão</dt>
                  <dd>{layout.version}</dd>
                </div>

                <div>
                  <dt>Atualizado</dt>
                  <dd>
                    {formatDate(layout.updated_at)}
                  </dd>
                </div>
              </dl>

              <div className="layout-card-actions">
                <button
                  className={
                    "button button-primary " +
                    "button-small"
                  }
                  onClick={() =>
                    void openEditor(layout.code)
                  }
                  type="button"
                >
                  <EditIcon size={15} />
                  Editar
                </button>

                <button
                  className={
                    "button button-secondary " +
                    "button-small"
                  }
                  onClick={() =>
                    setCloneSource(layout)
                  }
                  type="button"
                >
                  <CopyIcon size={15} />
                  Duplicar
                </button>

                {layout.active && (
                  <button
                    aria-label={
                      `Desativar layout ${layout.code}`
                    }
                    className={
                      "icon-button " +
                      "icon-button-danger"
                    }
                    onClick={() =>
                      void deactivate(layout)
                    }
                    type="button"
                  >
                    <TrashIcon size={16} />
                  </button>
                )}
              </div>
            </article>
          ))}
        </div>
      ) : (
        <div className="panel">
          <EmptyState
            icon={<LayoutIcon />}
            title="Nenhum layout cadastrado"
            description={
              "Crie ou importe o primeiro layout " +
              "para começar a converter arquivos."
            }
            action={
              <div className="page-action-group">
                <button
                  className="button button-secondary"
                  onClick={openJsonSelector}
                  type="button"
                >
                  <UploadIcon size={16} />
                  Importar JSON
                </button>

                <button
                  className="button button-primary"
                  onClick={() => {
                    setEditor(createBlankLayout());
                    setOriginalCode(null);
                  }}
                  type="button"
                >
                  <PlusIcon size={16} />
                  Criar layout
                </button>
              </div>
            }
          />
        </div>
      )}

      {cloneSource && (
        <div
          aria-labelledby="clone-title"
          aria-modal="true"
          className="modal-layer"
          role="dialog"
        >
          <button
            aria-label="Fechar"
            className="modal-backdrop"
            onClick={() =>
              setCloneSource(null)
            }
            type="button"
          />

          <form
            className="modal-card"
            onSubmit={cloneLayout}
          >
            <div className="modal-header">
              <span className="modal-icon">
                <CopyIcon />
              </span>

              <div>
                <h2 id="clone-title">
                  Duplicar layout{" "}
                  {cloneSource.code}
                </h2>

                <p>
                  A cópia terá todas as colunas
                  e regras atuais.
                </p>
              </div>
            </div>

            <label>
              <span className="field-label">
                Novo código
              </span>

              <input
                autoFocus
                className="text-input"
                maxLength={40}
                name="new_code"
                placeholder="Ex.: 120"
                required
              />
            </label>

            <label>
              <span className="field-label">
                Novo nome
              </span>

              <input
                className="text-input"
                defaultValue={
                  `${cloneSource.name} - cópia`
                }
                maxLength={160}
                name="new_name"
                required
              />
            </label>

            <div className="modal-actions">
              <button
                className="button button-ghost"
                disabled={saving}
                onClick={() =>
                  setCloneSource(null)
                }
                type="button"
              >
                Cancelar
              </button>

              <button
                className="button button-primary"
                disabled={saving}
                type="submit"
              >
                {saving
                  ? "Duplicando…"
                  : "Criar cópia"}
              </button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}

function parserLabel(
  parser: LayoutSummary["parser_type"],
): string {
  return {
    fixed_width: "Largura fixa",
    multi_space: "Múltiplos espaços",
    delimiter: "Delimitador",
  }[parser];
}

function normalizeImportedLayout(
  rawValue: unknown,
): LayoutDefinition {
  if (
    !rawValue ||
    typeof rawValue !== "object" ||
    Array.isArray(rawValue)
  ) {
    throw new Error(
      "O JSON precisa conter um objeto de layout.",
    );
  }

  const root = rawValue as Record<string, unknown>;

  const possibleLayout =
    root.layout &&
    typeof root.layout === "object" &&
    !Array.isArray(root.layout)
      ? (root.layout as Record<string, unknown>)
      : root;

  const rawFields = possibleLayout.fields;

  if (!Array.isArray(rawFields)) {
    throw new Error(
      'O JSON precisa possuir uma lista chamada "fields".',
    );
  }

  return {
    code: String(
      possibleLayout.code || "",
    )
      .trim()
      .toUpperCase(),

    name: String(
      possibleLayout.name || "",
    ).trim(),

    description:
      typeof possibleLayout.description === "string"
        ? possibleLayout.description.trim() || null
        : null,

    parser_type:
      String(
        possibleLayout.parser_type || "",
      ) as ParserType,

    delimiter:
      typeof possibleLayout.delimiter === "string"
        ? possibleLayout.delimiter
        : null,

    parser_options:
      isPlainObject(
        possibleLayout.parser_options,
      )
        ? possibleLayout.parser_options
        : {},

    output_delimiter:
      typeof possibleLayout.output_delimiter ===
      "string"
        ? possibleLayout.output_delimiter
        : ";",

    output_encoding:
      typeof possibleLayout.output_encoding ===
      "string"
        ? possibleLayout.output_encoding
        : "utf-8-sig",

    include_header:
      typeof possibleLayout.include_header ===
      "boolean"
        ? possibleLayout.include_header
        : true,

    skip_top_lines: toNonNegativeInteger(
      possibleLayout.skip_top_lines,
      0,
    ),

    skip_bottom_lines: toNonNegativeInteger(
      possibleLayout.skip_bottom_lines,
      0,
    ),

    ignore_blank_lines:
      typeof possibleLayout.ignore_blank_lines ===
      "boolean"
        ? possibleLayout.ignore_blank_lines
        : true,

    protect_csv_formula:
      typeof possibleLayout.protect_csv_formula ===
      "boolean"
        ? possibleLayout.protect_csv_formula
        : true,

    deduplicate_by: Array.isArray(
      possibleLayout.deduplicate_by,
    )
      ? possibleLayout.deduplicate_by
          .map((item) =>
            String(item).trim(),
          )
          .filter(Boolean)
      : [],

    active:
      typeof possibleLayout.active === "boolean"
        ? possibleLayout.active
        : true,

    fields: rawFields.map(
      (field, index) =>
        normalizeImportedField(field, index),
    ),
  };
}

function normalizeImportedField(
  rawField: unknown,
  index: number,
): LayoutField {
  if (
    !rawField ||
    typeof rawField !== "object" ||
    Array.isArray(rawField)
  ) {
    throw new Error(
      `O campo ${index + 1} do JSON é inválido.`,
    );
  }

  const field =
    rawField as Record<string, unknown>;

  const sourceType = String(
    field.source_type || "",
  ) as SourceType;

  const dataType = String(
    field.data_type || "text",
  ) as DataType;

  return {
    output_name: String(
      field.output_name || "",
    ).trim(),

    order_index: toNonNegativeInteger(
      field.order_index,
      index,
    ),

    source_type: sourceType,
    data_type: dataType,

    required:
      typeof field.required === "boolean"
        ? field.required
        : false,

    start_position:
      field.start_position === null ||
      field.start_position === undefined ||
      field.start_position === ""
        ? null
        : Number(field.start_position),

    end_position:
      field.end_position === null ||
      field.end_position === undefined ||
      field.end_position === ""
        ? null
        : Number(field.end_position),

    source_index:
      field.source_index === null ||
      field.source_index === undefined ||
      field.source_index === ""
        ? null
        : Number(field.source_index),

    fixed_value:
      field.fixed_value === null ||
      field.fixed_value === undefined
        ? null
        : String(field.fixed_value),

    default_value:
      field.default_value === null ||
      field.default_value === undefined
        ? null
        : String(field.default_value),

    max_length:
      field.max_length === null ||
      field.max_length === undefined ||
      field.max_length === ""
        ? null
        : Number(field.max_length),

    decimal_separator:
      typeof field.decimal_separator === "string"
        ? field.decimal_separator
        : ",",

    thousands_separator:
      field.thousands_separator === null
        ? null
        : typeof field.thousands_separator ===
            "string"
          ? field.thousands_separator
          : ".",

    decimal_scale: toNonNegativeInteger(
      field.decimal_scale,
      2,
    ),

    date_input_format:
      field.date_input_format === null ||
      field.date_input_format === undefined
        ? null
        : String(field.date_input_format),

    date_output_format:
      typeof field.date_output_format === "string"
        ? field.date_output_format
        : "%Y-%m-%d",

    transformations: Array.isArray(
      field.transformations,
    )
      ? field.transformations
          .map((item) =>
            String(item).trim(),
          )
          .filter(Boolean)
      : [],

    validation_rules: isPlainObject(
      field.validation_rules,
    )
      ? field.validation_rules
      : {},
  };
}

function validateImportedLayout(
  layout: LayoutDefinition,
): void {
  if (!layout.code) {
    throw new Error(
      'O JSON não possui o campo obrigatório "code".',
    );
  }

  if (!/^[A-Za-z0-9_-]+$/.test(layout.code)) {
    throw new Error(
      "O código do layout pode conter apenas " +
        "letras, números, hífen e sublinhado.",
    );
  }

  if (layout.name.length < 2) {
    throw new Error(
      'O JSON não possui um campo "name" válido.',
    );
  }

  if (
    !VALID_PARSER_TYPES.includes(
      layout.parser_type,
    )
  ) {
    throw new Error(
      "O tipo de leitura precisa ser " +
        "fixed_width, multi_space ou delimiter.",
    );
  }

  if (!layout.fields.length) {
    throw new Error(
      "O layout precisa possuir pelo menos uma coluna.",
    );
  }

  const fieldNames = new Set<string>();
  const orderIndexes = new Set<number>();

  layout.fields.forEach((field, index) => {
    const position = index + 1;

    if (!field.output_name) {
      throw new Error(
        `A coluna ${position} não possui output_name.`,
      );
    }

    const normalizedName =
      field.output_name.toLowerCase();

    if (fieldNames.has(normalizedName)) {
      throw new Error(
        `O nome de coluna "${field.output_name}" está duplicado.`,
      );
    }

    fieldNames.add(normalizedName);

    if (
      orderIndexes.has(field.order_index)
    ) {
      throw new Error(
        `A ordem ${field.order_index} está duplicada.`,
      );
    }

    orderIndexes.add(field.order_index);

    if (
      !VALID_SOURCE_TYPES.includes(
        field.source_type,
      )
    ) {
      throw new Error(
        `A coluna "${field.output_name}" possui ` +
          "um source_type inválido.",
      );
    }

    if (
      !VALID_DATA_TYPES.includes(
        field.data_type,
      )
    ) {
      throw new Error(
        `A coluna "${field.output_name}" possui ` +
          "um data_type inválido.",
      );
    }

    if (
      field.source_type === "position" &&
      (!field.start_position ||
        !field.end_position)
    ) {
      throw new Error(
        `Informe início e fim para a coluna ` +
          `"${field.output_name}".`,
      );
    }

    if (
      field.source_type === "position" &&
      field.start_position !== null &&
      field.end_position !== null &&
      field.end_position <
        field.start_position
    ) {
      throw new Error(
        `Na coluna "${field.output_name}", ` +
          "a posição final é menor que a inicial.",
      );
    }

    if (
      field.source_type === "index" &&
      field.source_index === null
    ) {
      throw new Error(
        `Informe source_index para a coluna ` +
          `"${field.output_name}".`,
      );
    }

    if (
      field.source_type === "fixed" &&
      field.fixed_value === null
    ) {
      throw new Error(
        `Informe fixed_value para a coluna ` +
          `"${field.output_name}".`,
      );
    }
  });
}

function serializeLayout(
  layout: LayoutDefinition,
) {
  return {
    code: layout.code,
    name: layout.name,
    description: layout.description,
    parser_type: layout.parser_type,
    delimiter: layout.delimiter,
    parser_options: layout.parser_options,
    output_delimiter: layout.output_delimiter,
    output_encoding: layout.output_encoding,
    include_header: layout.include_header,
    skip_top_lines: layout.skip_top_lines,
    skip_bottom_lines: layout.skip_bottom_lines,
    ignore_blank_lines:
      layout.ignore_blank_lines,
    protect_csv_formula:
      layout.protect_csv_formula,
    deduplicate_by: layout.deduplicate_by,
    active: layout.active,
    fields: layout.fields.map(
      serializeField,
    ),
  };
}

function serializeField(
  field: LayoutField,
) {
  return {
    output_name: field.output_name,
    order_index: field.order_index,
    source_type: field.source_type,
    data_type: field.data_type,
    required: field.required,
    start_position: field.start_position,
    end_position: field.end_position,
    source_index: field.source_index,
    fixed_value: field.fixed_value,
    default_value: field.default_value,
    max_length: field.max_length,
    decimal_separator:
      field.decimal_separator,
    thousands_separator:
      field.thousands_separator,
    decimal_scale: field.decimal_scale,
    date_input_format:
      field.date_input_format,
    date_output_format:
      field.date_output_format,
    transformations:
      field.transformations,
    validation_rules:
      field.validation_rules,
  };
}

function isPlainObject(
  value: unknown,
): value is Record<string, unknown> {
  return Boolean(
    value &&
      typeof value === "object" &&
      !Array.isArray(value),
  );
}

function toNonNegativeInteger(
  value: unknown,
  fallback: number,
): number {
  const parsed = Number(value);

  if (
    !Number.isInteger(parsed) ||
    parsed < 0
  ) {
    return fallback;
  }

  return parsed;
}