"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";

import { FileDropzone } from "@/components/file-dropzone";
import {
  AlertIcon,
  ArrowRightIcon,
  CheckIcon,
  DownloadIcon,
  EyeIcon,
  FileIcon,
  InfoIcon,
  LayoutIcon,
  RefreshIcon,
  RowsIcon,
  UploadIcon,
} from "@/components/icons";
import { StatusBadge } from "@/components/status-badge";
import { EmptyState, Spinner } from "@/components/ui";
import { useToast } from "@/components/toast-provider";
import {
  ApiError,
  apiFetch,
  directFetch,
  downloadDirect,
  uploadBatch,
} from "@/lib/api";
import { formatNumber, truncate } from "@/lib/format";
import type {
  ImportBatch,
  ImportIssue,
  LayoutSummary,
  PreviewResponse,
} from "@/types/api";

type OutputFormat = "csv" | "xlsx";
type StepStatus = "waiting" | "current" | "complete";

export default function NewImportPage() {
  const { showToast } = useToast();

  const [layouts, setLayouts] = useState<LayoutSummary[]>([]);
  const [layoutCode, setLayoutCode] = useState("");
  const [layoutSearch, setLayoutSearch] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [preview, setPreview] = useState<PreviewResponse | null>(null);
  const [result, setResult] = useState<ImportBatch | null>(null);
  const [loadingLayouts, setLoadingLayouts] = useState(true);
  const [previewing, setPreviewing] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [splitOutput, setSplitOutput] = useState(false);
  const [rowsPerFile, setRowsPerFile] = useState(5000);
  const [outputFormat, setOutputFormat] = useState<OutputFormat>("csv");
  const [error, setError] = useState<string | null>(null);

  const selectedLayout = useMemo(
    () => layouts.find((layout) => layout.code === layoutCode) || null,
    [layoutCode, layouts],
  );

  const filteredLayouts = useMemo(() => {
    const search = layoutSearch.trim().toLocaleLowerCase("pt-BR");

    if (!search) return layouts;

    return layouts.filter((layout) => {
      const content = [
        layout.code,
        layout.name,
        layout.description || "",
      ]
        .join(" ")
        .toLocaleLowerCase("pt-BR");

      return content.includes(search);
    });
  }, [layoutSearch, layouts]);

  const totalFileSize = useMemo(
    () => files.reduce((total, file) => total + file.size, 0),
    [files],
  );

  const readiness = useMemo(() => {
    if (result) return 100;

    let value = 0;
    if (layoutCode) value += 35;
    if (files.length > 0) value += 40;
    if (preview) value += 15;
    if (layoutCode && files.length > 0) value += 10;

    return Math.min(value, 100);
  }, [files.length, layoutCode, preview, result]);

  const loadLayouts = useCallback(async () => {
    setLoadingLayouts(true);
    setError(null);

    try {
      const data = await apiFetch<LayoutSummary[]>("/layouts");
      setLayouts(data);
      setLayoutCode((current) => current || data[0]?.code || "");
    } catch (exception) {
      setError(
        exception instanceof ApiError
          ? exception.message
          : "Não foi possível carregar os layouts.",
      );
    } finally {
      setLoadingLayouts(false);
    }
  }, []);

  useEffect(() => {
    void loadLayouts();
  }, [loadLayouts]);

  function resetDerivedState() {
    setPreview(null);
    setResult(null);
    setError(null);
    setProgress(0);
  }

  function selectLayout(code: string) {
    setLayoutCode(code);
    resetDerivedState();
  }

  async function createPreview() {
    if (!layoutCode || files.length === 0) return;

    setPreviewing(true);
    setPreview(null);
    setResult(null);
    setError(null);

    try {
      const body = new FormData();
      body.append("layout_code", layoutCode);
      body.append("file", files[0]);

      const data = await directFetch<PreviewResponse>("/imports/preview", {
        method: "POST",
        body,
      });

      setPreview(data);
      showToast("Prévia gerada. Confira as colunas e os alertas.", "success");
    } catch (exception) {
      setError(
        exception instanceof ApiError
          ? exception.message
          : "Não foi possível gerar a prévia.",
      );
    } finally {
      setPreviewing(false);
    }
  }

  async function processFiles() {
    if (!layoutCode || files.length === 0) return;

    if (splitOutput && (rowsPerFile < 1 || rowsPerFile > 100000)) {
      setError("Informe uma quantidade entre 1 e 100.000 linhas por arquivo.");
      return;
    }

    setProcessing(true);
    setResult(null);
    setError(null);
    setProgress(1);

    try {
      const body = new FormData();
      body.append("layout_code", layoutCode);
      body.append("output_format", outputFormat);
      body.append("split_output", splitOutput ? "true" : "false");
      body.append("rows_per_file", String(rowsPerFile));

      for (const file of files) {
        body.append("files", file);
      }

      const data = await uploadBatch<ImportBatch>("/imports", body, setProgress);
      setResult(data);

      showToast(
        data.status === "completed"
          ? "Importação concluída com sucesso."
          : "Importação concluída. Revise os alertas encontrados.",
        data.status === "completed" ? "success" : "info",
      );
    } catch (exception) {
      setError(
        exception instanceof ApiError
          ? exception.message
          : "Não foi possível processar os arquivos.",
      );
    } finally {
      setProcessing(false);
    }
  }

  async function downloadBundle() {
    if (!result) return;

    try {
      await downloadDirect(
        `/imports/${result.id}/bundle`,
        `importacao-${result.id}.zip`,
      );
    } catch (exception) {
      showToast(
        exception instanceof ApiError
          ? exception.message
          : "Falha no download.",
        "error",
      );
    }
  }

  function getStepStatus(step: number): StepStatus {
    if (result) return "complete";

    if (step === 1) return layoutCode ? "complete" : "current";
    if (step === 2) {
      if (files.length > 0) return "complete";
      return layoutCode ? "current" : "waiting";
    }
    if (step === 3) {
      if (preview) return "complete";
      return files.length > 0 ? "current" : "waiting";
    }

    return files.length > 0 ? "current" : "waiting";
  }

  return (
    <div className="optiplan-import-page">
      <style>{pageStyles}</style>

      <header className="import-hero">
        <div className="import-hero-content">
          <span className="import-kicker">
            <UploadIcon size={16} />
            Conversão inteligente
          </span>

          <h1>Nova importação</h1>

          <p>
            Transforme arquivos TXT, CSV ou DAT em uma saída pronta para uso,
            seguindo os layouts oficiais da Ramasa.
          </p>

          <div className="hero-tags" aria-label="Recursos da importação">
            <span>Até 20 arquivos por lote</span>
            <span>Saída em CSV ou Excel</span>
            <span>Validação antes de processar</span>
          </div>
        </div>

        <div className="readiness-card" aria-label="Progresso da configuração">
          <div
            className="readiness-ring"
            style={{
              background: `conic-gradient(#ff7a1a ${readiness}%, rgba(255,255,255,.18) 0)`,
            }}
          >
            <span>{readiness}%</span>
          </div>

          <div>
            <strong>
              {result
                ? "Importação concluída"
                : readiness >= 85
                  ? "Pronto para processar"
                  : "Prepare sua importação"}
            </strong>
            <small>
              {result
                ? "O resultado já está disponível."
                : "Complete as etapas para gerar o arquivo final."}
            </small>
          </div>
        </div>
      </header>

      <ol className="visual-stepper" aria-label="Etapas da importação">
        {[
          [1, "Layout", "Regra de leitura"],
          [2, "Arquivos", "Conteúdo de origem"],
          [3, "Prévia", "Validação dos dados"],
          [4, "Processar", "Gerar resultado"],
        ].map(([number, title, description]) => {
          const status = getStepStatus(Number(number));

          return (
            <li className={`step-${status}`} key={String(number)}>
              <span className="step-marker">
                {status === "complete" ? (
                  <CheckIcon size={16} />
                ) : (
                  number
                )}
              </span>
              <span className="step-copy">
                <strong>{title}</strong>
                <small>{description}</small>
              </span>
            </li>
          );
        })}
      </ol>

      {error && (
        <div className="operation-alert" role="alert">
          <span className="operation-alert-icon">
            <AlertIcon size={20} />
          </span>
          <div>
            <strong>Não foi possível concluir a operação</strong>
            <span>{error}</span>
          </div>
          <button
            aria-label="Fechar alerta"
            onClick={() => setError(null)}
            type="button"
          >
            ×
          </button>
        </div>
      )}

      <div className="import-layout">
        <div className="import-flow">
          <section className="flow-card">
            <div className="flow-card-header">
              <span className="flow-card-icon">
                <LayoutIcon size={21} />
              </span>
              <div>
                <span className="flow-card-step">Etapa 1</span>
                <h2>Escolha o layout</h2>
                <p>
                  O layout define como cada coluna será lida e organizada no
                  arquivo final.
                </p>
              </div>
            </div>

            {loadingLayouts ? (
              <div className="loading-state">
                <Spinner />
                <span>Carregando layouts disponíveis…</span>
              </div>
            ) : layouts.length ? (
              <>
                <div className="layout-toolbar">
                  <label className="layout-search">
                    <span>Buscar layout</span>
                    <input
                      disabled={processing || previewing}
                      onChange={(event) => setLayoutSearch(event.target.value)}
                      placeholder="Digite o código ou o nome"
                      type="search"
                      value={layoutSearch}
                    />
                  </label>

                  <span className="layout-counter">
                    {formatNumber(filteredLayouts.length)} encontrado(s)
                  </span>
                </div>

                {filteredLayouts.length ? (
                  <div className="layout-cards">
                    {filteredLayouts.map((layout) => {
                      const selected = layout.code === layoutCode;

                      return (
                        <button
                          aria-pressed={selected}
                          className={selected ? "is-selected" : ""}
                          disabled={processing || previewing}
                          key={layout.id}
                          onClick={() => selectLayout(layout.code)}
                          type="button"
                        >
                          <span className="layout-code-badge">{layout.code}</span>
                          <span className="layout-card-copy">
                            <strong>{layout.name}</strong>
                            <small>
                              {layout.description ||
                                `${layout.field_count} campos configurados`}
                            </small>
                          </span>
                          <span className="layout-selected-icon">
                            <CheckIcon size={15} />
                          </span>
                        </button>
                      );
                    })}
                  </div>
                ) : (
                  <div className="search-empty-state">
                    <LayoutIcon size={24} />
                    <strong>Nenhum layout encontrado</strong>
                    <span>Tente pesquisar por outro código ou nome.</span>
                  </div>
                )}
              </>
            ) : (
              <EmptyState
                action={
                  <Link className="button button-primary" href="/layouts">
                    Cadastrar layout
                  </Link>
                }
                description="Cadastre um layout antes de iniciar a importação."
                icon={<LayoutIcon />}
                title="Nenhum layout ativo"
              />
            )}
          </section>

          <section className="flow-card">
            <div className="flow-card-header">
              <span className="flow-card-icon">
                <FileIcon size={21} />
              </span>
              <div>
                <span className="flow-card-step">Etapa 2</span>
                <h2>Adicione os arquivos</h2>
                <p>
                  Envie até 20 arquivos no mesmo lote. Os formatos aceitos são
                  TXT, CSV e DAT.
                </p>
              </div>
            </div>

            <div className={!layoutCode ? "dropzone-disabled-wrap" : ""}>
              <FileDropzone
                disabled={processing || previewing || !layoutCode}
                files={files}
                onChange={(next) => {
                  setFiles(next);
                  resetDerivedState();
                }}
              />
            </div>

            {!layoutCode && (
              <div className="inline-guidance">
                <InfoIcon size={17} />
                <span>Selecione um layout para liberar o envio de arquivos.</span>
              </div>
            )}

            {files.length > 0 && (
              <div className="file-summary">
                <div className="file-summary-stat">
                  <strong>{formatNumber(files.length)}</strong>
                  <span>{files.length === 1 ? "arquivo" : "arquivos"}</span>
                </div>
                <div className="file-summary-stat">
                  <strong>{formatBytes(totalFileSize)}</strong>
                  <span>tamanho total</span>
                </div>
                <div className="selected-file-list">
                  {files.slice(0, 3).map((file) => (
                    <span key={`${file.name}-${file.size}`}>
                      <FileIcon size={14} />
                      {truncate(file.name, 35)}
                    </span>
                  ))}
                  {files.length > 3 && (
                    <span>+ {files.length - 3} arquivo(s)</span>
                  )}
                </div>
              </div>
            )}
          </section>

          {files.length > 0 && (
            <section className="flow-card preview-flow-card">
              <div className="flow-card-header preview-heading">
                <span className="flow-card-icon">
                  <EyeIcon size={21} />
                </span>
                <div>
                  <span className="flow-card-step">Etapa 3</span>
                  <h2>Valide antes de processar</h2>
                  <p>
                    A prévia usa o primeiro arquivo e não cria registro no
                    histórico.
                  </p>
                </div>
                <button
                  className="preview-button"
                  disabled={previewing || processing}
                  onClick={() => void createPreview()}
                  type="button"
                >
                  {previewing ? (
                    <>
                      <Spinner />
                      Gerando prévia…
                    </>
                  ) : (
                    <>
                      <EyeIcon size={17} />
                      {preview ? "Atualizar prévia" : "Gerar prévia"}
                    </>
                  )}
                </button>
              </div>

              {!preview && !previewing && (
                <div className="preview-callout">
                  <span className="preview-callout-icon">
                    <InfoIcon size={21} />
                  </span>
                  <span>
                    <strong>Evite erros antes do processamento</strong>
                    <small>
                      Confira colunas, posições, separadores e possíveis linhas
                      inválidas.
                    </small>
                  </span>
                </div>
              )}

              {preview && <PreviewPanel preview={preview} />}
            </section>
          )}

          {result && (
            <ResultPanel
              onDownload={() => void downloadBundle()}
              result={result}
            />
          )}
        </div>

        <aside className="configuration-panel">
          <div className="configuration-sticky">
            <div className="configuration-heading">
              <span>Etapa 4</span>
              <h2>Configuração da saída</h2>
              <p>Revise as escolhas antes de iniciar o processamento.</p>
            </div>

            <div className="configuration-checklist">
              <div className={layoutCode ? "is-ready" : ""}>
                <span>{layoutCode ? <CheckIcon size={14} /> : "1"}</span>
                <div>
                  <strong>Layout</strong>
                  <small>
                    {selectedLayout
                      ? `${selectedLayout.code} · ${selectedLayout.name}`
                      : "Não selecionado"}
                  </small>
                </div>
              </div>

              <div className={files.length > 0 ? "is-ready" : ""}>
                <span>{files.length > 0 ? <CheckIcon size={14} /> : "2"}</span>
                <div>
                  <strong>Arquivos</strong>
                  <small>
                    {files.length > 0
                      ? `${formatNumber(files.length)} arquivo(s) · ${formatBytes(totalFileSize)}`
                      : "Nenhum arquivo adicionado"}
                  </small>
                </div>
              </div>

              <div className={preview ? "is-ready" : ""}>
                <span>{preview ? <CheckIcon size={14} /> : "3"}</span>
                <div>
                  <strong>Prévia</strong>
                  <small>
                    {preview
                      ? `${formatNumber(preview.valid_rows)} linha(s) válida(s)`
                      : "Opcional, mas recomendada"}
                  </small>
                </div>
              </div>
            </div>

            <div className="configuration-section">
              <div className="configuration-section-title">
                <span className="configuration-section-icon">
                  <FileIcon size={17} />
                </span>
                <div>
                  <strong>Formato de saída</strong>
                  <small>Escolha como o resultado será gerado.</small>
                </div>
              </div>

              <div className="format-grid" role="radiogroup" aria-label="Formato de saída">
                <label className={outputFormat === "csv" ? "is-selected" : ""}>
                  <input
                    checked={outputFormat === "csv"}
                    disabled={processing || previewing}
                    name="output-format"
                    onChange={() => {
                      setOutputFormat("csv");
                      resetDerivedState();
                    }}
                    type="radio"
                    value="csv"
                  />
                  <span className="format-icon">CSV</span>
                  <strong>CSV</strong>
                  <small>Ideal para integração</small>
                  <span className="format-check">
                    <CheckIcon size={13} />
                  </span>
                </label>

                <label className={outputFormat === "xlsx" ? "is-selected" : ""}>
                  <input
                    checked={outputFormat === "xlsx"}
                    disabled={processing || previewing}
                    name="output-format"
                    onChange={() => {
                      setOutputFormat("xlsx");
                      resetDerivedState();
                    }}
                    type="radio"
                    value="xlsx"
                  />
                  <span className="format-icon">XLSX</span>
                  <strong>Excel</strong>
                  <small>Pronto para abrir</small>
                  <span className="format-check">
                    <CheckIcon size={13} />
                  </span>
                </label>
              </div>
            </div>

            <div className="configuration-section split-section">
              <div className="split-heading">
                <span className="configuration-section-icon">
                  <RowsIcon size={17} />
                </span>
                <div>
                  <strong>Dividir o resultado</strong>
                  <small>Gere arquivos menores quando necessário.</small>
                </div>
                <label className="modern-switch">
                  <input
                    checked={splitOutput}
                    disabled={processing || previewing}
                    onChange={(event) => {
                      setSplitOutput(event.target.checked);
                      resetDerivedState();
                    }}
                    type="checkbox"
                  />
                  <span />
                </label>
              </div>

              {splitOutput && (
                <div className="split-controls">
                  <label>
                    <span>Linhas válidas por arquivo</span>
                    <input
                      disabled={processing || previewing}
                      max={100000}
                      min={1}
                      onChange={(event) => {
                        const value = Number(event.target.value);
                        setRowsPerFile(Number.isFinite(value) ? value : 5000);
                        resetDerivedState();
                      }}
                      step={1000}
                      type="number"
                      value={rowsPerFile}
                    />
                  </label>

                  <div className="split-presets" aria-label="Tamanhos rápidos">
                    {[1000, 5000, 10000, 20000].map((value) => (
                      <button
                        className={rowsPerFile === value ? "is-selected" : ""}
                        disabled={processing || previewing}
                        key={value}
                        onClick={() => {
                          setRowsPerFile(value);
                          resetDerivedState();
                        }}
                        type="button"
                      >
                        {formatNumber(value)}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {processing && (
              <div className="processing-card" aria-live="polite">
                <div>
                  <span>
                    <Spinner />
                    Processando lote
                  </span>
                  <strong>{progress}%</strong>
                </div>
                <div className="processing-track">
                  <span style={{ width: `${progress}%` }} />
                </div>
                <small>Não feche esta página durante o processamento.</small>
              </div>
            )}

            <button
              className="process-button"
              disabled={
                !layoutCode ||
                files.length === 0 ||
                processing ||
                previewing
              }
              onClick={() => void processFiles()}
              type="button"
            >
              {processing ? (
                <>
                  <Spinner />
                  Processando…
                </>
              ) : (
                <>
                  <UploadIcon size={18} />
                  Processar {files.length > 1 ? `${files.length} arquivos` : "arquivo"}
                </>
              )}
            </button>

            <p className="configuration-note">
              Linhas inválidas não entram no resultado e permanecem disponíveis
              no relatório de erros.
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}

function PreviewPanel({ preview }: { preview: PreviewResponse }) {
  return (
    <div className="visual-preview-panel">
      <div className="preview-metric-grid">
        <div>
          <span>Total lido</span>
          <strong>{formatNumber(preview.total_rows_read)}</strong>
        </div>
        <div className="is-good">
          <span>Linhas válidas</span>
          <strong>{formatNumber(preview.valid_rows)}</strong>
        </div>
        <div className={preview.invalid_rows ? "is-bad" : ""}>
          <span>Com erro</span>
          <strong>{formatNumber(preview.invalid_rows)}</strong>
        </div>
        <div className={preview.duplicate_rows ? "is-warning" : ""}>
          <span>Duplicadas</span>
          <strong>{formatNumber(preview.duplicate_rows)}</strong>
        </div>
      </div>

      <div className="preview-file-info">
        <span>
          <FileIcon size={16} />
          {preview.file_name}
        </span>
        <small>Codificação detectada: {preview.detected_encoding}</small>
      </div>

      {preview.rows.length > 0 ? (
        <div className="visual-table-wrap">
          <table className="visual-data-table">
            <thead>
              <tr>
                <th>Linha</th>
                <th>Status</th>
                {preview.columns.map((column) => (
                  <th key={column}>{column}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {preview.rows.slice(0, 15).map((row, index) => (
                <tr key={`${row._row_number || index}-${index}`}>
                  <td>{row._row_number || index + 1}</td>
                  <td>
                    <span
                      className={`preview-row-status status-${row._status || "válido"}`}
                    >
                      {row._status || "válido"}
                    </span>
                  </td>
                  {preview.columns.map((column) => (
                    <td key={column} title={row[column] || ""}>
                      {truncate(row[column] || "", 40) || (
                        <span className="empty-value">vazio</span>
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="preview-empty">Nenhuma linha válida para exibir.</div>
      )}

      {preview.issues.length > 0 && (
        <IssueList
          issues={preview.issues.slice(0, 20)}
          total={preview.issues.length}
        />
      )}
    </div>
  );
}

function IssueList({ issues, total }: { issues: ImportIssue[]; total: number }) {
  return (
    <div className="visual-issue-box">
      <div className="visual-issue-header">
        <span>
          <AlertIcon size={18} />
          <strong>Alertas encontrados</strong>
        </span>
        <small>
          Exibindo {issues.length} de {total}
        </small>
      </div>

      <ul>
        {issues.map((issue, index) => (
          <li key={`${issue.row_number}-${issue.code}-${index}`}>
            <span className={`severity-${issue.severity}`}>
              {issue.severity === "error" ? "Erro" : "Aviso"}
            </span>
            <span>
              <strong>
                Linha {issue.row_number}
                {issue.field_name ? ` · ${issue.field_name}` : ""}
              </strong>
              <small>{issue.message}</small>
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function ResultPanel({
  result,
  onDownload,
}: {
  result: ImportBatch;
  onDownload: () => void;
}) {
  const completed = result.status === "completed";

  return (
    <section className={`visual-result-panel ${completed ? "is-success" : "is-warning"}`}>
      <div className="result-top">
        <span className="result-main-icon">
          {completed ? <CheckIcon size={28} /> : <AlertIcon size={28} />}
        </span>
        <div>
          <span>Processamento finalizado</span>
          <h2>
            {completed
              ? "Todos os arquivos foram convertidos"
              : "Conversão concluída com alertas"}
          </h2>
          <StatusBadge status={result.status} />
        </div>
      </div>

      <div className="result-stat-grid">
        <div>
          <span>Arquivos enviados</span>
          <strong>{formatNumber(result.total_files)}</strong>
        </div>
        <div>
          <span>Concluídos</span>
          <strong>{formatNumber(result.success_files)}</strong>
        </div>
        <div>
          <span>Linhas válidas</span>
          <strong>{formatNumber(result.valid_rows)}</strong>
        </div>
        <div>
          <span>Rejeitadas</span>
          <strong>{formatNumber(result.invalid_rows)}</strong>
        </div>
        <div>
          <span>Duplicadas</span>
          <strong>{formatNumber(result.duplicate_rows)}</strong>
        </div>
      </div>

      <div className="result-button-row">
        {result.has_bundle && (
          <button className="result-primary-button" onClick={onDownload} type="button">
            <DownloadIcon size={17} />
            Baixar resultado em ZIP
          </button>
        )}
        <Link className="result-secondary-button" href={`/historico/${result.id}`}>
          Ver detalhes
          <ArrowRightIcon size={16} />
        </Link>
        <button
          className="result-ghost-button"
          onClick={() => window.location.reload()}
          type="button"
        >
          <RefreshIcon size={16} />
          Nova importação
        </button>
      </div>
    </section>
  );
}

function formatBytes(bytes: number): string {
  if (bytes <= 0) return "0 KB";

  const units = ["B", "KB", "MB", "GB"];
  const index = Math.min(
    Math.floor(Math.log(bytes) / Math.log(1024)),
    units.length - 1,
  );
  const value = bytes / 1024 ** index;

  return `${value.toFixed(index === 0 ? 0 : 1).replace(".", ",")} ${units[index]}`;
}

const pageStyles = `
  .optiplan-import-page {
    --brand: #073a5a;
    --brand-strong: #052b43;
    --brand-soft: #eaf3f8;
    --orange: #ff7a1a;
    --orange-soft: #fff2e8;
    --surface: #ffffff;
    --surface-muted: #f6f8fa;
    --border: #dce5eb;
    --border-strong: #c5d3dc;
    --text: #18242d;
    --muted: #667784;
    --success: #17824b;
    --success-soft: #eaf8f1;
    --warning: #b96b08;
    --warning-soft: #fff5e5;
    --danger: #bd2f39;
    --danger-soft: #fff0f1;
    display: grid;
    gap: 1.35rem;
    width: min(100%, 1560px);
    margin: 0 auto;
    color: var(--text);
  }

  .optiplan-import-page * {
    box-sizing: border-box;
  }

  .import-hero {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 2rem;
    overflow: hidden;
    min-height: 230px;
    padding: clamp(1.75rem, 3vw, 3rem);
    border-radius: 28px;
    background:
      radial-gradient(circle at 85% 20%, rgba(255, 122, 26, .26), transparent 26%),
      linear-gradient(135deg, #073a5a 0%, #0b4b73 58%, #0e5d8d 100%);
    box-shadow: 0 22px 60px rgba(7, 58, 90, .18);
    color: #fff;
  }

  .import-hero::after {
    content: "";
    position: absolute;
    right: -80px;
    bottom: -140px;
    width: 360px;
    height: 360px;
    border: 1px solid rgba(255, 255, 255, .12);
    border-radius: 50%;
    box-shadow:
      0 0 0 42px rgba(255, 255, 255, .035),
      0 0 0 86px rgba(255, 255, 255, .025);
  }

  .import-hero-content,
  .readiness-card {
    position: relative;
    z-index: 1;
  }

  .import-hero-content {
    max-width: 780px;
  }

  .import-kicker {
    display: inline-flex;
    align-items: center;
    gap: .5rem;
    margin-bottom: .8rem;
    padding: .42rem .72rem;
    border: 1px solid rgba(255,255,255,.18);
    border-radius: 999px;
    background: rgba(255,255,255,.09);
    font-size: .76rem;
    font-weight: 800;
    letter-spacing: .08em;
    text-transform: uppercase;
  }

  .import-hero h1 {
    margin: 0;
    font-size: clamp(2.2rem, 4vw, 4.2rem);
    line-height: .98;
    letter-spacing: -.045em;
  }

  .import-hero p {
    max-width: 700px;
    margin: 1rem 0 1.25rem;
    color: rgba(255,255,255,.8);
    font-size: clamp(.98rem, 1.35vw, 1.12rem);
    line-height: 1.65;
  }

  .hero-tags {
    display: flex;
    flex-wrap: wrap;
    gap: .55rem;
  }

  .hero-tags span {
    padding: .5rem .7rem;
    border-radius: 10px;
    background: rgba(255,255,255,.1);
    color: rgba(255,255,255,.9);
    font-size: .8rem;
    font-weight: 700;
  }

  .readiness-card {
    display: flex;
    align-items: center;
    gap: 1rem;
    min-width: 300px;
    padding: 1rem;
    border: 1px solid rgba(255,255,255,.15);
    border-radius: 20px;
    background: rgba(3, 31, 48, .34);
    backdrop-filter: blur(14px);
  }

  .readiness-ring {
    display: grid;
    place-items: center;
    flex: 0 0 76px;
    width: 76px;
    height: 76px;
    border-radius: 50%;
  }

  .readiness-ring::before {
    content: "";
    grid-area: 1 / 1;
    width: 60px;
    height: 60px;
    border-radius: 50%;
    background: #0a405f;
  }

  .readiness-ring span {
    grid-area: 1 / 1;
    z-index: 1;
    font-size: .95rem;
    font-weight: 900;
  }

  .readiness-card > div:last-child {
    display: grid;
    gap: .28rem;
  }

  .readiness-card strong {
    font-size: .95rem;
  }

  .readiness-card small {
    color: rgba(255,255,255,.7);
    line-height: 1.45;
  }

  .visual-stepper {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    margin: 0;
    padding: .75rem;
    border: 1px solid var(--border);
    border-radius: 20px;
    background: var(--surface);
    box-shadow: 0 10px 32px rgba(27, 50, 66, .06);
    list-style: none;
  }

  .visual-stepper li {
    position: relative;
    display: flex;
    align-items: center;
    gap: .8rem;
    min-width: 0;
    padding: .75rem 1rem;
    border-radius: 14px;
  }

  .visual-stepper li:not(:last-child)::after {
    content: "";
    position: absolute;
    top: 50%;
    right: -.28rem;
    width: .55rem;
    height: 1px;
    background: var(--border);
  }

  .step-marker {
    display: grid;
    place-items: center;
    flex: 0 0 34px;
    width: 34px;
    height: 34px;
    border: 1px solid var(--border-strong);
    border-radius: 50%;
    color: var(--muted);
    font-size: .82rem;
    font-weight: 900;
  }

  .step-copy {
    display: grid;
    min-width: 0;
    gap: .18rem;
  }

  .step-copy strong {
    font-size: .86rem;
  }

  .step-copy small {
    overflow: hidden;
    color: var(--muted);
    font-size: .72rem;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .step-current {
    background: var(--brand-soft);
  }

  .step-current .step-marker {
    border-color: var(--brand);
    background: var(--brand);
    color: #fff;
    box-shadow: 0 0 0 5px rgba(7, 58, 90, .08);
  }

  .step-complete .step-marker {
    border-color: var(--success);
    background: var(--success-soft);
    color: var(--success);
  }

  .operation-alert {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) auto;
    align-items: center;
    gap: .85rem;
    padding: 1rem 1.1rem;
    border: 1px solid #f3c6ca;
    border-radius: 16px;
    background: var(--danger-soft);
  }

  .operation-alert-icon {
    display: grid;
    place-items: center;
    width: 38px;
    height: 38px;
    border-radius: 12px;
    background: #fff;
    color: var(--danger);
  }

  .operation-alert > div {
    display: grid;
    gap: .2rem;
  }

  .operation-alert strong {
    color: #8f1f2a;
    font-size: .9rem;
  }

  .operation-alert span {
    color: #74434a;
    font-size: .82rem;
  }

  .operation-alert button {
    width: 32px;
    height: 32px;
    border: 0;
    border-radius: 10px;
    background: transparent;
    color: var(--danger);
    font-size: 1.25rem;
    cursor: pointer;
  }

  .import-layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 380px;
    gap: 1.35rem;
    align-items: start;
  }

  .import-flow {
    display: grid;
    gap: 1.15rem;
    min-width: 0;
  }

  .flow-card,
  .configuration-panel,
  .visual-result-panel {
    border: 1px solid var(--border);
    border-radius: 22px;
    background: var(--surface);
    box-shadow: 0 14px 42px rgba(26, 45, 59, .055);
  }

  .flow-card {
    padding: clamp(1.1rem, 2vw, 1.6rem);
  }

  .flow-card-header {
    display: flex;
    align-items: flex-start;
    gap: .95rem;
    margin-bottom: 1.2rem;
  }

  .flow-card-icon,
  .configuration-section-icon {
    display: grid;
    place-items: center;
    flex: 0 0 auto;
    width: 42px;
    height: 42px;
    border-radius: 14px;
    background: var(--brand-soft);
    color: var(--brand);
  }

  .flow-card-header > div {
    min-width: 0;
  }

  .flow-card-step,
  .configuration-heading > span {
    display: block;
    margin-bottom: .2rem;
    color: var(--orange);
    font-size: .7rem;
    font-weight: 900;
    letter-spacing: .09em;
    text-transform: uppercase;
  }

  .flow-card-header h2,
  .configuration-heading h2,
  .visual-result-panel h2 {
    margin: 0;
    color: var(--brand-strong);
    font-size: 1.15rem;
    letter-spacing: -.02em;
  }

  .flow-card-header p,
  .configuration-heading p {
    margin: .3rem 0 0;
    color: var(--muted);
    font-size: .84rem;
    line-height: 1.55;
  }

  .loading-state {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: .65rem;
    min-height: 180px;
    border: 1px dashed var(--border-strong);
    border-radius: 16px;
    color: var(--muted);
    font-size: .85rem;
  }

  .layout-toolbar {
    display: flex;
    align-items: end;
    justify-content: space-between;
    gap: 1rem;
    margin-bottom: 1rem;
  }

  .layout-search {
    display: grid;
    flex: 1 1 340px;
    max-width: 480px;
    gap: .38rem;
  }

  .layout-search > span {
    color: var(--brand-strong);
    font-size: .74rem;
    font-weight: 800;
  }

  .layout-search input,
  .split-controls input {
    width: 100%;
    height: 44px;
    border: 1px solid var(--border-strong);
    border-radius: 12px;
    background: #fff;
    padding: 0 .85rem;
    color: var(--text);
    outline: none;
    transition: border-color .18s ease, box-shadow .18s ease;
  }

  .layout-search input:focus,
  .split-controls input:focus {
    border-color: var(--brand);
    box-shadow: 0 0 0 4px rgba(7, 58, 90, .09);
  }

  .layout-counter {
    padding-bottom: .7rem;
    color: var(--muted);
    font-size: .75rem;
    white-space: nowrap;
  }

  .layout-cards {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: .75rem;
  }

  .layout-cards button {
    position: relative;
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) auto;
    align-items: center;
    gap: .8rem;
    min-height: 86px;
    padding: .85rem;
    border: 1px solid var(--border);
    border-radius: 15px;
    background: #fff;
    color: inherit;
    text-align: left;
    cursor: pointer;
    transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
  }

  .layout-cards button:hover:not(:disabled) {
    transform: translateY(-2px);
    border-color: #9bb7c8;
    box-shadow: 0 10px 22px rgba(20, 47, 64, .08);
  }

  .layout-cards button.is-selected {
    border-color: var(--brand);
    background: linear-gradient(135deg, #fff, #f1f7fa);
    box-shadow: 0 0 0 3px rgba(7, 58, 90, .08);
  }

  .layout-code-badge {
    display: grid;
    place-items: center;
    min-width: 54px;
    height: 38px;
    border-radius: 11px;
    background: var(--surface-muted);
    color: var(--brand);
    font-size: .78rem;
    font-weight: 900;
  }

  .is-selected .layout-code-badge {
    background: var(--brand);
    color: #fff;
  }

  .layout-card-copy {
    display: grid;
    min-width: 0;
    gap: .25rem;
  }

  .layout-card-copy strong {
    overflow: hidden;
    color: var(--brand-strong);
    font-size: .86rem;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .layout-card-copy small {
    display: -webkit-box;
    overflow: hidden;
    color: var(--muted);
    font-size: .74rem;
    line-height: 1.4;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
  }

  .layout-selected-icon {
    display: grid;
    place-items: center;
    width: 25px;
    height: 25px;
    border: 1px solid var(--border);
    border-radius: 50%;
    color: transparent;
  }

  .is-selected .layout-selected-icon {
    border-color: var(--success);
    background: var(--success);
    color: #fff;
  }

  .search-empty-state {
    display: grid;
    justify-items: center;
    gap: .35rem;
    padding: 2.2rem 1rem;
    border: 1px dashed var(--border-strong);
    border-radius: 16px;
    color: var(--muted);
    text-align: center;
  }

  .search-empty-state strong {
    color: var(--brand-strong);
  }

  .dropzone-disabled-wrap {
    opacity: .58;
  }

  .inline-guidance {
    display: flex;
    align-items: center;
    gap: .5rem;
    margin-top: .8rem;
    color: var(--muted);
    font-size: .78rem;
  }

  .file-summary {
    display: grid;
    grid-template-columns: auto auto minmax(0, 1fr);
    gap: 1rem;
    align-items: center;
    margin-top: 1rem;
    padding: .9rem;
    border: 1px solid var(--border);
    border-radius: 14px;
    background: var(--surface-muted);
  }

  .file-summary-stat {
    display: grid;
    gap: .15rem;
    min-width: 90px;
  }

  .file-summary-stat strong {
    color: var(--brand-strong);
    font-size: 1rem;
  }

  .file-summary-stat span {
    color: var(--muted);
    font-size: .7rem;
  }

  .selected-file-list {
    display: flex;
    flex-wrap: wrap;
    justify-content: flex-end;
    gap: .4rem;
  }

  .selected-file-list span {
    display: inline-flex;
    align-items: center;
    gap: .35rem;
    max-width: 260px;
    padding: .38rem .55rem;
    border: 1px solid var(--border);
    border-radius: 9px;
    background: #fff;
    color: var(--muted);
    font-size: .7rem;
  }

  .preview-heading {
    align-items: center;
  }

  .preview-heading > div {
    flex: 1;
  }

  .preview-button,
  .process-button,
  .result-primary-button,
  .result-secondary-button,
  .result-ghost-button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: .5rem;
    border-radius: 12px;
    font-weight: 800;
    text-decoration: none;
    cursor: pointer;
    transition: transform .18s ease, box-shadow .18s ease, background .18s ease;
  }

  .preview-button {
    flex: 0 0 auto;
    min-height: 42px;
    padding: 0 .9rem;
    border: 1px solid var(--border-strong);
    background: #fff;
    color: var(--brand);
  }

  .preview-button:hover:not(:disabled),
  .result-secondary-button:hover,
  .result-ghost-button:hover {
    background: var(--brand-soft);
  }

  button:disabled {
    cursor: not-allowed;
    opacity: .58;
  }

  .preview-callout {
    display: flex;
    align-items: center;
    gap: .85rem;
    padding: 1rem;
    border: 1px dashed #aac2d1;
    border-radius: 15px;
    background: #f8fbfd;
  }

  .preview-callout-icon {
    display: grid;
    place-items: center;
    flex: 0 0 40px;
    width: 40px;
    height: 40px;
    border-radius: 12px;
    background: var(--brand-soft);
    color: var(--brand);
  }

  .preview-callout > span:last-child {
    display: grid;
    gap: .2rem;
  }

  .preview-callout strong {
    color: var(--brand-strong);
    font-size: .84rem;
  }

  .preview-callout small {
    color: var(--muted);
    line-height: 1.5;
  }

  .configuration-panel {
    overflow: hidden;
  }

  .configuration-sticky {
    position: sticky;
    top: 1rem;
    display: grid;
    gap: 1rem;
    padding: 1.2rem;
  }

  .configuration-heading {
    padding-bottom: 1rem;
    border-bottom: 1px solid var(--border);
  }

  .configuration-checklist {
    display: grid;
    gap: .55rem;
  }

  .configuration-checklist > div {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    align-items: center;
    gap: .7rem;
    padding: .72rem;
    border-radius: 12px;
    background: var(--surface-muted);
  }

  .configuration-checklist > div > span {
    display: grid;
    place-items: center;
    width: 28px;
    height: 28px;
    border: 1px solid var(--border-strong);
    border-radius: 50%;
    color: var(--muted);
    font-size: .72rem;
    font-weight: 900;
  }

  .configuration-checklist > div.is-ready > span {
    border-color: var(--success);
    background: var(--success-soft);
    color: var(--success);
  }

  .configuration-checklist > div > div {
    display: grid;
    min-width: 0;
    gap: .15rem;
  }

  .configuration-checklist strong {
    color: var(--brand-strong);
    font-size: .78rem;
  }

  .configuration-checklist small {
    overflow: hidden;
    color: var(--muted);
    font-size: .68rem;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .configuration-section {
    padding: .95rem;
    border: 1px solid var(--border);
    border-radius: 16px;
    background: #fff;
  }

  .configuration-section-title,
  .split-heading {
    display: flex;
    align-items: center;
    gap: .7rem;
  }

  .configuration-section-icon {
    width: 36px;
    height: 36px;
    border-radius: 11px;
  }

  .configuration-section-title > div,
  .split-heading > div {
    display: grid;
    flex: 1;
    gap: .15rem;
  }

  .configuration-section-title strong,
  .split-heading strong {
    color: var(--brand-strong);
    font-size: .8rem;
  }

  .configuration-section-title small,
  .split-heading small {
    color: var(--muted);
    font-size: .68rem;
    line-height: 1.4;
  }

  .format-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: .55rem;
    margin-top: .85rem;
  }

  .format-grid label {
    position: relative;
    display: grid;
    justify-items: start;
    gap: .18rem;
    min-height: 112px;
    padding: .75rem;
    border: 1px solid var(--border);
    border-radius: 13px;
    background: var(--surface-muted);
    cursor: pointer;
  }

  .format-grid label.is-selected {
    border-color: var(--brand);
    background: var(--brand-soft);
    box-shadow: 0 0 0 3px rgba(7, 58, 90, .07);
  }

  .format-grid input {
    position: absolute;
    opacity: 0;
    pointer-events: none;
  }

  .format-icon {
    display: grid;
    place-items: center;
    min-width: 42px;
    height: 28px;
    margin-bottom: .18rem;
    border-radius: 8px;
    background: #fff;
    color: var(--brand);
    font-size: .62rem;
    font-weight: 900;
    box-shadow: 0 3px 10px rgba(24, 44, 58, .08);
  }

  .format-grid strong {
    color: var(--brand-strong);
    font-size: .8rem;
  }

  .format-grid small {
    color: var(--muted);
    font-size: .65rem;
  }

  .format-check {
    position: absolute;
    top: .65rem;
    right: .65rem;
    display: grid;
    place-items: center;
    width: 22px;
    height: 22px;
    border: 1px solid var(--border);
    border-radius: 50%;
    color: transparent;
  }

  .is-selected .format-check {
    border-color: var(--success);
    background: var(--success);
    color: #fff;
  }

  .modern-switch {
    position: relative;
    flex: 0 0 auto;
    width: 44px;
    height: 25px;
  }

  .modern-switch input {
    position: absolute;
    opacity: 0;
  }

  .modern-switch span {
    position: absolute;
    inset: 0;
    border-radius: 999px;
    background: #cbd7de;
    cursor: pointer;
    transition: background .18s ease;
  }

  .modern-switch span::after {
    content: "";
    position: absolute;
    top: 3px;
    left: 3px;
    width: 19px;
    height: 19px;
    border-radius: 50%;
    background: #fff;
    box-shadow: 0 2px 5px rgba(0,0,0,.18);
    transition: transform .18s ease;
  }

  .modern-switch input:checked + span {
    background: var(--brand);
  }

  .modern-switch input:checked + span::after {
    transform: translateX(19px);
  }

  .split-controls {
    display: grid;
    gap: .7rem;
    margin-top: .85rem;
    padding-top: .85rem;
    border-top: 1px solid var(--border);
  }

  .split-controls label {
    display: grid;
    gap: .35rem;
  }

  .split-controls label > span {
    color: var(--brand-strong);
    font-size: .72rem;
    font-weight: 800;
  }

  .split-presets {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: .35rem;
  }

  .split-presets button {
    min-height: 33px;
    border: 1px solid var(--border);
    border-radius: 9px;
    background: #fff;
    color: var(--muted);
    font-size: .65rem;
    font-weight: 800;
    cursor: pointer;
  }

  .split-presets button.is-selected {
    border-color: var(--brand);
    background: var(--brand-soft);
    color: var(--brand);
  }

  .processing-card {
    display: grid;
    gap: .55rem;
    padding: .85rem;
    border: 1px solid #bad2df;
    border-radius: 14px;
    background: #f4f9fc;
  }

  .processing-card > div:first-child {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: .75rem;
  }

  .processing-card > div:first-child span {
    display: inline-flex;
    align-items: center;
    gap: .45rem;
    color: var(--brand-strong);
    font-size: .76rem;
    font-weight: 800;
  }

  .processing-card strong {
    color: var(--brand);
    font-size: .78rem;
  }

  .processing-track {
    overflow: hidden;
    height: 8px;
    border-radius: 999px;
    background: #dce9f0;
  }

  .processing-track span {
    display: block;
    height: 100%;
    border-radius: inherit;
    background: linear-gradient(90deg, var(--brand), var(--orange));
    transition: width .22s ease;
  }

  .processing-card small,
  .configuration-note {
    color: var(--muted);
    font-size: .67rem;
    line-height: 1.45;
  }

  .process-button {
    width: 100%;
    min-height: 50px;
    border: 0;
    background: linear-gradient(135deg, var(--orange), #f06200);
    color: #fff;
    box-shadow: 0 12px 24px rgba(255, 122, 26, .24);
  }

  .process-button:hover:not(:disabled) {
    transform: translateY(-2px);
    box-shadow: 0 16px 30px rgba(255, 122, 26, .32);
  }

  .configuration-note {
    margin: -.15rem 0 0;
    text-align: center;
  }

  .visual-preview-panel {
    display: grid;
    gap: 1rem;
  }

  .preview-metric-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: .7rem;
  }

  .preview-metric-grid > div {
    display: grid;
    gap: .25rem;
    padding: .85rem;
    border: 1px solid var(--border);
    border-radius: 14px;
    background: var(--surface-muted);
  }

  .preview-metric-grid span {
    color: var(--muted);
    font-size: .7rem;
  }

  .preview-metric-grid strong {
    color: var(--brand-strong);
    font-size: 1.3rem;
  }

  .preview-metric-grid .is-good {
    border-color: #b7dfc9;
    background: var(--success-soft);
  }

  .preview-metric-grid .is-good strong {
    color: var(--success);
  }

  .preview-metric-grid .is-bad {
    border-color: #efc0c4;
    background: var(--danger-soft);
  }

  .preview-metric-grid .is-bad strong {
    color: var(--danger);
  }

  .preview-metric-grid .is-warning {
    border-color: #ecd0a3;
    background: var(--warning-soft);
  }

  .preview-metric-grid .is-warning strong {
    color: var(--warning);
  }

  .preview-file-info {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: .75rem .85rem;
    border: 1px solid var(--border);
    border-radius: 12px;
    background: #fff;
  }

  .preview-file-info span {
    display: inline-flex;
    align-items: center;
    gap: .45rem;
    color: var(--brand-strong);
    font-size: .78rem;
    font-weight: 800;
  }

  .preview-file-info small {
    color: var(--muted);
    font-size: .7rem;
  }

  .visual-table-wrap {
    overflow: auto;
    max-width: 100%;
    border: 1px solid var(--border);
    border-radius: 15px;
  }

  .visual-data-table {
    width: 100%;
    min-width: 780px;
    border-collapse: collapse;
  }

  .visual-data-table th,
  .visual-data-table td {
    padding: .72rem .8rem;
    border-bottom: 1px solid #edf1f4;
    font-size: .72rem;
    text-align: left;
    white-space: nowrap;
  }

  .visual-data-table th {
    position: sticky;
    top: 0;
    z-index: 1;
    background: #f2f6f8;
    color: var(--brand-strong);
    font-weight: 900;
  }

  .visual-data-table tbody tr:hover {
    background: #f9fbfc;
  }

  .preview-row-status {
    display: inline-flex;
    align-items: center;
    min-height: 25px;
    padding: 0 .55rem;
    border-radius: 999px;
    background: var(--success-soft);
    color: var(--success);
    font-size: .62rem;
    font-weight: 900;
    text-transform: capitalize;
  }

  .status-erro,
  .status-inválido {
    background: var(--danger-soft);
    color: var(--danger);
  }

  .empty-value {
    color: #9aa7af;
    font-style: italic;
  }

  .preview-empty {
    padding: 2rem;
    border: 1px dashed var(--border-strong);
    border-radius: 14px;
    color: var(--muted);
    text-align: center;
  }

  .visual-issue-box {
    overflow: hidden;
    border: 1px solid #edd1a7;
    border-radius: 15px;
    background: var(--warning-soft);
  }

  .visual-issue-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: .85rem 1rem;
    border-bottom: 1px solid #edd1a7;
  }

  .visual-issue-header > span {
    display: inline-flex;
    align-items: center;
    gap: .45rem;
    color: var(--warning);
    font-size: .8rem;
  }

  .visual-issue-header small {
    color: #846434;
    font-size: .68rem;
  }

  .visual-issue-box ul {
    display: grid;
    gap: 0;
    max-height: 320px;
    margin: 0;
    padding: 0;
    overflow: auto;
    list-style: none;
  }

  .visual-issue-box li {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: .7rem;
    padding: .75rem 1rem;
    border-bottom: 1px solid rgba(185, 107, 8, .12);
  }

  .visual-issue-box li:last-child {
    border-bottom: 0;
  }

  .visual-issue-box li > span:last-child {
    display: grid;
    gap: .18rem;
  }

  .visual-issue-box li strong {
    color: #6f4c1e;
    font-size: .72rem;
  }

  .visual-issue-box li small {
    color: #856c49;
    font-size: .68rem;
    line-height: 1.45;
  }

  .severity-error,
  .severity-warning {
    align-self: start;
    padding: .25rem .45rem;
    border-radius: 7px;
    font-size: .6rem;
    font-weight: 900;
  }

  .severity-error {
    background: var(--danger-soft);
    color: var(--danger);
  }

  .severity-warning {
    background: #fff;
    color: var(--warning);
  }

  .visual-result-panel {
    overflow: hidden;
    padding: 1.25rem;
  }

  .visual-result-panel.is-success {
    border-color: #b8ddc7;
    background: linear-gradient(180deg, #fff 0%, #f5fbf7 100%);
  }

  .visual-result-panel.is-warning {
    border-color: #ead2ad;
    background: linear-gradient(180deg, #fff 0%, #fffaf2 100%);
  }

  .result-top {
    display: flex;
    align-items: flex-start;
    gap: .9rem;
  }

  .result-main-icon {
    display: grid;
    place-items: center;
    flex: 0 0 52px;
    width: 52px;
    height: 52px;
    border-radius: 16px;
    background: var(--success-soft);
    color: var(--success);
  }

  .is-warning .result-main-icon {
    background: var(--warning-soft);
    color: var(--warning);
  }

  .result-top > div {
    display: grid;
    gap: .25rem;
  }

  .result-top > div > span {
    color: var(--muted);
    font-size: .72rem;
    font-weight: 800;
    text-transform: uppercase;
  }

  .result-stat-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: .65rem;
    margin-top: 1.1rem;
  }

  .result-stat-grid > div {
    display: grid;
    gap: .25rem;
    padding: .8rem;
    border: 1px solid var(--border);
    border-radius: 13px;
    background: rgba(255,255,255,.78);
  }

  .result-stat-grid span {
    color: var(--muted);
    font-size: .68rem;
  }

  .result-stat-grid strong {
    color: var(--brand-strong);
    font-size: 1.1rem;
  }

  .result-button-row {
    display: flex;
    flex-wrap: wrap;
    gap: .55rem;
    margin-top: 1rem;
  }

  .result-primary-button,
  .result-secondary-button,
  .result-ghost-button {
    min-height: 42px;
    padding: 0 .85rem;
    font-size: .76rem;
  }

  .result-primary-button {
    border: 0;
    background: var(--brand);
    color: #fff;
  }

  .result-secondary-button {
    border: 1px solid var(--border-strong);
    background: #fff;
    color: var(--brand);
  }

  .result-ghost-button {
    border: 0;
    background: transparent;
    color: var(--muted);
  }

  @media (max-width: 1180px) {
    .import-layout {
      grid-template-columns: 1fr;
    }

    .configuration-sticky {
      position: static;
    }

    .configuration-panel {
      order: -1;
    }

    .configuration-sticky {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .configuration-heading,
    .configuration-checklist,
    .process-button,
    .configuration-note,
    .processing-card {
      grid-column: 1 / -1;
    }
  }

  @media (max-width: 860px) {
    .import-hero {
      align-items: flex-start;
      flex-direction: column;
    }

    .readiness-card {
      width: 100%;
      min-width: 0;
    }

    .visual-stepper {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .visual-stepper li:nth-child(2)::after {
      display: none;
    }

    .layout-cards,
    .preview-metric-grid {
      grid-template-columns: 1fr 1fr;
    }

    .result-stat-grid {
      grid-template-columns: repeat(3, minmax(0, 1fr));
    }

    .file-summary {
      grid-template-columns: 1fr 1fr;
    }

    .selected-file-list {
      grid-column: 1 / -1;
      justify-content: flex-start;
    }
  }

  @media (max-width: 640px) {
    .optiplan-import-page {
      gap: 1rem;
    }

    .import-hero {
      min-height: 0;
      padding: 1.35rem;
      border-radius: 20px;
    }

    .import-hero h1 {
      font-size: 2.35rem;
    }

    .hero-tags {
      display: grid;
    }

    .visual-stepper {
      grid-template-columns: 1fr;
      gap: .15rem;
    }

    .visual-stepper li:not(:last-child)::after {
      display: none;
    }

    .layout-toolbar,
    .preview-heading,
    .preview-file-info {
      align-items: stretch;
      flex-direction: column;
    }

    .layout-counter {
      padding-bottom: 0;
    }

    .layout-cards,
    .preview-metric-grid,
    .configuration-sticky,
    .format-grid,
    .result-stat-grid {
      grid-template-columns: 1fr;
    }

    .preview-button {
      width: 100%;
    }

    .file-summary {
      grid-template-columns: 1fr;
    }

    .selected-file-list {
      grid-column: auto;
    }

    .split-presets {
      grid-template-columns: repeat(2, 1fr);
    }

    .result-button-row > * {
      width: 100%;
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .optiplan-import-page *,
    .optiplan-import-page *::before,
    .optiplan-import-page *::after {
      scroll-behavior: auto !important;
      transition: none !important;
      animation: none !important;
    }
  }
`;