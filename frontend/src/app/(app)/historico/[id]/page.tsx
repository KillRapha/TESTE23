"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import {
  AlertIcon,
  ChevronLeftIcon,
  DownloadIcon,
  FileIcon,
  HistoryIcon,
  RefreshIcon,
  RowsIcon,
} from "@/components/icons";
import { StatusBadge } from "@/components/status-badge";
import { EmptyState, MetricCard, PageHeader, Skeleton } from "@/components/ui";
import { useToast } from "@/components/toast-provider";
import { ApiError, apiFetch, downloadDirect } from "@/lib/api";
import { formatBytes, formatDate, formatNumber } from "@/lib/format";
import type { ImportBatch, ImportFileRecord } from "@/types/api";

export default function ImportDetailPage() {
  const params = useParams<{ id: string }>();
  const { showToast } = useToast();
  const [batch, setBatch] = useState<ImportBatch | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setBatch(await apiFetch<ImportBatch>(`/imports/${params.id}`));
    } catch (exception) {
      setError(exception instanceof ApiError ? exception.message : "Não foi possível abrir a importação.");
    } finally {
      setLoading(false);
    }
  }, [params.id]);

  useEffect(() => { void load(); }, [load]);

  async function download(path: string, fallback: string) {
    try {
      await downloadDirect(path, fallback);
    } catch (exception) {
      showToast(exception instanceof ApiError ? exception.message : "Falha no download.", "error");
    }
  }

  return (
    <>
      <PageHeader
        eyebrow="Detalhe da importação"
        title={batch ? `Lote ${batch.id.slice(0, 8).toUpperCase()}` : "Importação"}
        description={batch ? `${batch.layout_code} · ${batch.layout_name} · versão ${batch.layout_version}` : "Carregando dados do lote…"}
        actions={<div className="page-action-group"><Link className="button button-secondary" href="/historico"><ChevronLeftIcon size={17} /> Voltar</Link><button className="button button-secondary" onClick={() => void load()} type="button"><RefreshIcon size={17} /> Atualizar</button></div>}
      />

      {error && <div className="alert alert-error" role="alert"><AlertIcon /><div><strong>Não foi possível abrir este lote</strong><span>{error}</span></div></div>}

      {loading ? (
        <div className="detail-loading"><Skeleton className="detail-hero-skeleton" /><div className="metric-grid"><Skeleton className="metric-skeleton" /><Skeleton className="metric-skeleton" /><Skeleton className="metric-skeleton" /><Skeleton className="metric-skeleton" /></div><Skeleton className="table-block-skeleton" /></div>
      ) : batch ? (
        <>
          <section className="panel batch-hero">
            <div>
              <span className="batch-id-label">STATUS DO PROCESSAMENTO</span>
              <div className="batch-status-line"><StatusBadge status={batch.status} /><span>Iniciado em {formatDate(batch.started_at)}</span><span>Finalizado em {formatDate(batch.completed_at)}</span></div>
              {batch.error_message && <p className="batch-error-message">{batch.error_message}</p>}
            </div>
            {batch.has_bundle && <button className="button button-primary button-large" onClick={() => void download(`/imports/${batch.id}/bundle`, `importacao-${batch.id}.zip`)} type="button"><DownloadIcon size={18} /> Baixar pacote ZIP</button>}
          </section>

          <section className="metric-grid detail-metrics">
            <MetricCard icon={<FileIcon />} label="Arquivos enviados" value={formatNumber(batch.total_files)} hint={`${formatNumber(batch.success_files)} processados · ${formatNumber(batch.error_files)} falhas`} tone="accent" />
            <MetricCard icon={<RowsIcon />} label="Linhas encontradas" value={formatNumber(batch.total_rows)} hint="Somatório de todos os arquivos" />
            <MetricCard icon={<HistoryIcon />} label="Linhas válidas" value={formatNumber(batch.valid_rows)} hint="Incluídas nos CSVs" tone="success" />
            <MetricCard icon={<AlertIcon />} label="Ocorrências" value={formatNumber(batch.invalid_rows + batch.duplicate_rows)} hint={`${formatNumber(batch.invalid_rows)} inválidas · ${formatNumber(batch.duplicate_rows)} duplicadas`} tone={batch.invalid_rows + batch.duplicate_rows ? "warning" : "neutral"} />
          </section>

          <section className="panel files-detail-panel">
            <div className="panel-header"><div><h2>Arquivos do lote</h2><p>Resultados e relatórios individuais.</p></div></div>
            <div className="file-detail-list">
              {batch.files.map((file) => <FileDetail batchId={batch.id} download={download} file={file} key={file.id} />)}
            </div>
          </section>
        </>
      ) : !error ? <EmptyState icon={<HistoryIcon />} title="Importação não encontrada" description="O registro solicitado não existe ou não está mais disponível." action={<Link className="button button-secondary" href="/historico">Voltar ao histórico</Link>} /> : null}
    </>
  );
}

function FileDetail({ batchId, file, download }: { batchId: string; file: ImportFileRecord; download: (path: string, fallback: string) => Promise<void> }) {
  const [expanded, setExpanded] = useState(file.issues.length > 0);
  return (
    <article className="file-detail-card">
      <div className="file-detail-summary">
        <span className="file-detail-icon"><FileIcon size={21} /></span>
        <div className="file-detail-name"><strong>{file.original_name}</strong><small>{formatBytes(file.size_bytes)} · {file.detected_encoding || "codificação indisponível"}</small></div>
        <StatusBadge status={file.status} />
        <div className="file-stats"><span><strong>{formatNumber(file.valid_rows)}</strong><small>válidas</small></span><span><strong>{formatNumber(file.invalid_rows)}</strong><small>erros</small></span><span><strong>{formatNumber(file.duplicate_rows)}</strong><small>duplicadas</small></span></div>
        <div className="file-actions">
          {file.has_output && (
            <button
              className="button button-secondary button-small"
              onClick={() =>
                void download(
                  `/imports/${batchId}/files/${file.id}/output`,
                  file.output_name || "resultado.csv",
                )
              }
              type="button"
            >
              <DownloadIcon size={15} />
              {file.output_name?.toLowerCase().endsWith(".zip")
                ? "Partes ZIP"
                : "CSV"}
            </button>
          )}
          {file.has_error_report && <button className="button button-secondary button-small" onClick={() => void download(`/imports/${batchId}/files/${file.id}/errors`, `erros-${file.original_name}.csv`)} type="button"><DownloadIcon size={15} /> Erros</button>}
          {file.issues.length > 0 && <button className="button button-ghost button-small" onClick={() => setExpanded((value) => !value)} type="button">{expanded ? "Ocultar" : "Ver ocorrências"}</button>}
        </div>
      </div>
      {file.error_message && <div className="file-failure"><AlertIcon size={17} /> {file.error_message}</div>}
      {expanded && file.issues.length > 0 && (
        <div className="file-issues-table table-scroll">
          <table className="data-table compact-table">
            <thead><tr><th>Linha</th><th>Campo</th><th>Tipo</th><th>Mensagem</th><th>Valor</th></tr></thead>
            <tbody>{file.issues.map((issue, index) => <tr key={`${issue.row_number}-${issue.code}-${index}`}><td>{issue.row_number}</td><td>{issue.field_name || "—"}</td><td><span className={`issue-severity issue-${issue.severity}`}>{issue.severity === "error" ? "Erro" : "Aviso"}</span></td><td>{issue.message}</td><td className="monospace-cell">{issue.raw_value || "—"}</td></tr>)}</tbody>
          </table>
        </div>
      )}
    </article>
  );
}