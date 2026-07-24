"use client";

import Link from "next/link";

import {
  useCallback,
  useEffect,
  useState,
} from "react";

import {
  ArrowRightIcon,
  CalendarIcon,
  CheckIcon,
  HistoryIcon,
  LayoutIcon,
  RefreshIcon,
  RowsIcon,
  TrendIcon,
  UploadIcon,
} from "@/components/icons";

import { StatusBadge } from "@/components/status-badge";

import {
  EmptyState,
  MetricCard,
  PageHeader,
  Skeleton,
} from "@/components/ui";

import {
  ApiError,
  apiFetch,
} from "@/lib/api";

import {
  formatCompactNumber,
  formatDate,
  formatNumber,
} from "@/lib/format";

import type {
  DashboardSummary,
  ImportListResponse,
  LayoutSummary,
} from "@/types/api";

export default function DashboardPage() {
  const [summary, setSummary] =
    useState<DashboardSummary | null>(null);

  const [recent, setRecent] =
    useState<ImportListResponse | null>(null);

  const [layouts, setLayouts] =
    useState<LayoutSummary[]>([]);

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);

    const results = await Promise.allSettled([
      apiFetch<DashboardSummary>(
        "/dashboard/summary",
      ),

      apiFetch<ImportListResponse>(
        "/imports?page=1&page_size=6",
      ),

      apiFetch<LayoutSummary[]>(
        "/layouts",
      ),
    ]);

    const [
      summaryResult,
      recentResult,
      layoutsResult,
    ] = results;

    const errors: string[] = [];

    if (summaryResult.status === "fulfilled") {
      setSummary(summaryResult.value);
    } else {
      errors.push(
        getErrorMessage(
          summaryResult.reason,
          "Não foi possível carregar os indicadores.",
        ),
      );
    }

    if (recentResult.status === "fulfilled") {
      setRecent(recentResult.value);
    } else {
      errors.push(
        getErrorMessage(
          recentResult.reason,
          "Não foi possível carregar as importações recentes.",
        ),
      );
    }

    if (layoutsResult.status === "fulfilled") {
      setLayouts(layoutsResult.value);
    } else {
      errors.push(
        getErrorMessage(
          layoutsResult.reason,
          "Não foi possível carregar os layouts.",
        ),
      );
    }

    if (errors.length > 0) {
      setError(errors[0]);
    }

    setLoading(false);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const firstLoading =
    loading &&
    !summary &&
    !recent &&
    layouts.length === 0;

  return (
    <>
      <PageHeader
        eyebrow="Operação"
        title="Visão geral"
        description={
          "Acompanhe as importações, os registros processados " +
          "e os layouts disponíveis no Optiplan Ramasa."
        }
        actions={
          <button
            aria-busy={loading}
            className="button button-secondary"
            disabled={loading}
            onClick={() => void load()}
            type="button"
          >
            <RefreshIcon size={17} />

            {loading
              ? "Atualizando..."
              : "Atualizar dados"}
          </button>
        }
      />

      {error && (
        <div
          className="alert alert-error"
          role="alert"
        >
          <div>
            <strong>
              Parte dos dados não pôde ser atualizada
            </strong>

            <span>{error}</span>
          </div>

          <button
            className={
              "button button-secondary " +
              "button-small"
            }
            disabled={loading}
            onClick={() => void load()}
            type="button"
          >
            Tentar novamente
          </button>
        </div>
      )}

      <section
        aria-label="Indicadores operacionais"
        className="metric-grid"
      >
        {firstLoading || !summary ? (
          Array.from({
            length: 4,
          }).map((_, index) => (
            <Skeleton
              className="metric-skeleton"
              key={index}
            />
          ))
        ) : (
          <>
            <MetricCard
              icon={<CalendarIcon />}
              label="Importações hoje"
              value={formatNumber(
                summary.imported_today,
              )}
              hint={
                `${formatNumber(
                  summary.imported_this_month,
                )} realizadas neste mês`
              }
              tone="accent"
            />

            <MetricCard
              icon={<RowsIcon />}
              label="Linhas processadas"
              value={formatCompactNumber(
                summary.processed_rows_this_month,
              )}
              hint={
                `${formatNumber(
                  summary.processed_files_this_month,
                )} arquivos processados no mês`
              }
            />

            <MetricCard
              icon={<TrendIcon />}
              label="Taxa de sucesso"
              value={
                `${summary.recent_success_rate
                  .toFixed(1)
                  .replace(".", ",")}%`
              }
              hint={
                `${formatNumber(
                  summary.invalid_rows_this_month,
                )} linhas rejeitadas no mês`
              }
              tone="success"
            />

            <MetricCard
              icon={<LayoutIcon />}
              label="Layouts ativos"
              value={formatNumber(
                summary.active_layouts,
              )}
              hint={
                summary.last_import_at
                  ? `Última importação em ${formatDate(
                      summary.last_import_at,
                    )}`
                  : "Nenhuma importação registrada"
              }
              tone="neutral"
            />
          </>
        )}
      </section>

      <section
        aria-label="Ações principais"
        className="dashboard-actions"
      >
        <Link
          className={
            "quick-action " +
            "quick-action-primary"
          }
          href="/importacoes/nova"
        >
          <span className="quick-action-icon">
            <UploadIcon size={24} />
          </span>

          <span>
            <strong>Nova importação</strong>

            <small>
              Converter arquivos para CSV ou Excel
            </small>
          </span>

          <ArrowRightIcon size={19} />
        </Link>

        <Link
          className="quick-action"
          href="/historico"
        >
          <span className="quick-action-icon">
            <HistoryIcon size={24} />
          </span>

          <span>
            <strong>
              Consultar histórico
            </strong>

            <small>
              Ver resultados, erros e downloads
            </small>
          </span>

          <ArrowRightIcon size={19} />
        </Link>

        <Link
          className="quick-action"
          href="/layouts"
        >
          <span className="quick-action-icon">
            <LayoutIcon size={24} />
          </span>

          <span>
            <strong>
              Gerenciar layouts
            </strong>

            <small>
              Configurar colunas, posições e regras
            </small>
          </span>

          <ArrowRightIcon size={19} />
        </Link>
      </section>

      <div className="dashboard-columns">
        <section
          aria-labelledby="recent-imports-title"
          className="panel"
        >
          <div className="panel-header">
            <div>
              <h2 id="recent-imports-title">
                Importações recentes
              </h2>

              <p>
                Últimos arquivos processados pelo sistema.
              </p>
            </div>

            <Link
              className="text-link"
              href="/historico"
            >
              Ver histórico

              <ArrowRightIcon size={15} />
            </Link>
          </div>

          {firstLoading ? (
            <div className="table-skeleton">
              <Skeleton />
              <Skeleton />
              <Skeleton />
              <Skeleton />
            </div>
          ) : recent?.items.length ? (
            <div className="table-scroll">
              <table className="data-table compact-table">
                <thead>
                  <tr>
                    <th>Importação</th>
                    <th>Layout</th>
                    <th>Arquivos</th>
                    <th>Linhas</th>
                    <th>Status</th>
                    <th>Data</th>
                  </tr>
                </thead>

                <tbody>
                  {recent.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <Link
                          className="row-link"
                          href={`/historico/${item.id}`}
                        >
                          {item.id
                            .slice(0, 8)
                            .toUpperCase()}
                        </Link>
                      </td>

                      <td>
                        <span className="layout-code">
                          {item.layout_code}
                        </span>

                        {" "}

                        {item.layout_name}
                      </td>

                      <td>
                        {formatNumber(
                          item.total_files,
                        )}
                      </td>

                      <td>
                        {formatNumber(
                          item.total_rows,
                        )}
                      </td>

                      <td>
                        <StatusBadge
                          status={item.status}
                        />
                      </td>

                      <td>
                        {formatDate(
                          item.created_at,
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState
              action={
                <Link
                  className="button button-primary"
                  href="/importacoes/nova"
                >
                  Criar primeira importação
                </Link>
              }
              description={
                "Quando um arquivo for processado, " +
                "o resultado aparecerá aqui."
              }
              icon={<HistoryIcon />}
              title="Nenhuma importação registrada"
            />
          )}
        </section>

        <aside
          aria-labelledby="available-layouts-title"
          className="panel layouts-overview"
        >
          <div className="panel-header">
            <div>
              <h2 id="available-layouts-title">
                Layouts disponíveis
              </h2>

              <p>
                Estruturas prontas para processamento.
              </p>
            </div>
          </div>

          {firstLoading ? (
            <div className="list-skeleton">
              <Skeleton />
              <Skeleton />
              <Skeleton />
            </div>
          ) : layouts.length ? (
            <ul className="layout-mini-list">
              {layouts
                .filter((layout) => layout.active)
                .slice(0, 6)
                .map((layout) => (
                  <li key={layout.id}>
                    <span className="layout-avatar">
                      {layout.code
                        .slice(0, 3)
                        .toUpperCase()}
                    </span>

                    <span>
                      <strong>
                        {layout.name}
                      </strong>

                      <small>
                        {formatNumber(
                          layout.field_count,
                        )}{" "}
                        campos · versão{" "}
                        {layout.version}
                      </small>
                    </span>

                    <CheckIcon size={17} />
                  </li>
                ))}
            </ul>
          ) : (
            <EmptyState
              description={
                "Cadastre ou importe um layout " +
                "antes de processar arquivos."
              }
              icon={<LayoutIcon />}
              title="Nenhum layout ativo"
            />
          )}

          <Link
            className={
              "button button-secondary " +
              "button-full"
            }
            href="/layouts"
          >
            Abrir layouts
          </Link>
        </aside>
      </div>
    </>
  );
}

function getErrorMessage(
  error: unknown,
  fallback: string,
): string {
  if (error instanceof ApiError) {
    return error.message;
  }

  if (
    error instanceof Error &&
    error.message
  ) {
    return error.message;
  }

  return fallback;
}