"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import {
  ChevronLeftIcon,
  ChevronRightIcon,
  EyeIcon,
  HistoryIcon,
  RefreshIcon,
  SearchIcon,
} from "@/components/icons";
import { StatusBadge } from "@/components/status-badge";
import { EmptyState, PageHeader, Skeleton } from "@/components/ui";
import { ApiError, apiFetch } from "@/lib/api";
import { formatDate, formatNumber } from "@/lib/format";
import type { ImportListResponse, LayoutSummary } from "@/types/api";

const STATUS_OPTIONS = [
  ["", "Todos os status"],
  ["completed", "Concluídas"],
  ["completed_with_errors", "Com alertas"],
  ["failed", "Falhas"],
  ["processing", "Processando"],
];

export default function HistoryPage() {
  const [data, setData] = useState<ImportListResponse | null>(null);
  const [layouts, setLayouts] = useState<LayoutSummary[]>([]);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [status, setStatus] = useState("");
  const [layoutCode, setLayoutCode] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError(null);

    const query = new URLSearchParams({
      page: String(page),
      page_size: "20",
    });

    if (status) {
      query.set("status", status);
    }

    if (layoutCode) {
      query.set("layout_code", layoutCode);
    }

    if (appliedSearch) {
      query.set("search", appliedSearch);
    }

    try {
      const imports = await apiFetch<ImportListResponse>(
        `/imports?${query.toString()}`,
      );

      setData(imports);
    } catch (exception) {
      setError(
        exception instanceof ApiError
          ? exception.message
          : "Não foi possível consultar o histórico.",
      );
    } finally {
      setLoading(false);
    }
  }, [appliedSearch, layoutCode, page, status]);

  const loadLayouts = useCallback(async () => {
    try {
      const layoutList = await apiFetch<LayoutSummary[]>(
        "/layouts?include_inactive=true",
      );

      setLayouts(layoutList);
    } catch (exception) {
      setError(
        exception instanceof ApiError
          ? exception.message
          : "Não foi possível carregar os layouts.",
      );
    }
  }, []);

  useEffect(() => {
    void loadLayouts();
  }, [loadLayouts]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  function applyFilters(event: FormEvent) {
    event.preventDefault();
    setPage(1);
    setAppliedSearch(search.trim());
  }

  function clearFilters() {
    setSearch("");
    setAppliedSearch("");
    setStatus("");
    setLayoutCode("");
    setPage(1);
  }

  return (
    <>
      <PageHeader
        eyebrow="Rastreabilidade"
        title="Histórico de importações"
        description="Consulte lotes processados, arquivos gerados e ocorrências de validação."
        actions={
          <button
            className="button button-secondary"
            onClick={() => void loadHistory()}
            type="button"
          >
            <RefreshIcon size={17} />
            Atualizar
          </button>
        }
      />

      <section className="panel filters-panel">
        <form className="history-filters" onSubmit={applyFilters}>
          <div className="search-field">
            <SearchIcon size={18} />

            <input
              aria-label="Buscar no histórico"
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Arquivo, código do layout ou ID…"
              type="search"
              value={search}
            />
          </div>

          <select
            aria-label="Filtrar por status"
            className="select-input"
            onChange={(event) => {
              setStatus(event.target.value);
              setPage(1);
            }}
            value={status}
          >
            {STATUS_OPTIONS.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>

          <select
            aria-label="Filtrar por layout"
            className="select-input"
            onChange={(event) => {
              setLayoutCode(event.target.value);
              setPage(1);
            }}
            value={layoutCode}
          >
            <option value="">Todos os layouts</option>

            {layouts.map((layout) => (
              <option key={layout.id} value={layout.code}>
                {layout.code} · {layout.name}
              </option>
            ))}
          </select>

          <button className="button button-primary" type="submit">
            Pesquisar
          </button>

          {(appliedSearch || status || layoutCode) && (
            <button
              className="button button-ghost"
              onClick={clearFilters}
              type="button"
            >
              Limpar
            </button>
          )}
        </form>
      </section>

      {error && (
        <div className="alert alert-error" role="alert">
          <div>
            <strong>Falha na consulta</strong>
            <span>{error}</span>
          </div>
        </div>
      )}

      <section className="panel history-panel">
        <div className="panel-header">
          <div>
            <h2>Registros</h2>

            <p>
              {data
                ? `${formatNumber(data.total)} ${
                    data.total === 1
                      ? "importação encontrada"
                      : "importações encontradas"
                  }`
                : "Carregando…"}
            </p>
          </div>
        </div>

        {loading ? (
          <div className="table-skeleton">
            <Skeleton />
            <Skeleton />
            <Skeleton />
            <Skeleton />
            <Skeleton />
          </div>
        ) : data?.items.length ? (
          <>
            <div className="table-scroll">
              <table className="data-table history-table">
                <thead>
                  <tr>
                    <th>Identificação</th>
                    <th>Layout</th>
                    <th>Arquivos</th>
                    <th>Linhas</th>
                    <th>Resultado</th>
                    <th>Status</th>
                    <th>Processada em</th>
                    <th>
                      <span className="sr-only">Ações</span>
                    </th>
                  </tr>
                </thead>

                <tbody>
                  {data.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <Link
                          className="row-link id-link"
                          href={`/historico/${item.id}`}
                        >
                          {item.id.slice(0, 8).toUpperCase()}
                        </Link>

                        <small className="cell-subtext">
                          v{item.layout_version}
                        </small>
                      </td>

                      <td>
                        <span className="layout-code">
                          {item.layout_code}
                        </span>

                        <small className="cell-subtext">
                          {item.layout_name}
                        </small>
                      </td>

                      <td>{formatNumber(item.total_files)}</td>

                      <td>{formatNumber(item.total_rows)}</td>

                      <td>
                        <span className="result-count result-count-good">
                          {formatNumber(item.valid_rows)} válidas
                        </span>

                        {(item.invalid_rows > 0 ||
                          item.duplicate_rows > 0) && (
                          <small className="cell-subtext cell-warning">
                            {formatNumber(
                              item.invalid_rows + item.duplicate_rows,
                            )}{" "}
                            ocorrências
                          </small>
                        )}
                      </td>

                      <td>
                        <StatusBadge status={item.status} />
                      </td>

                      <td>{formatDate(item.created_at)}</td>

                      <td>
                        <Link
                          aria-label={`Abrir importação ${item.id}`}
                          className="icon-button table-action"
                          href={`/historico/${item.id}`}
                        >
                          <EyeIcon size={17} />
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="pagination">
              <span>
                Página {data.page} de {Math.max(data.total_pages, 1)}
              </span>

              <div>
                <button
                  aria-label="Página anterior"
                  className="icon-button"
                  disabled={data.page <= 1}
                  onClick={() =>
                    setPage((current) => Math.max(1, current - 1))
                  }
                  type="button"
                >
                  <ChevronLeftIcon />
                </button>

                <button
                  aria-label="Próxima página"
                  className="icon-button"
                  disabled={data.page >= data.total_pages}
                  onClick={() => setPage((current) => current + 1)}
                  type="button"
                >
                  <ChevronRightIcon />
                </button>
              </div>
            </div>
          </>
        ) : (
          <EmptyState
            icon={<HistoryIcon />}
            title="Nenhum registro encontrado"
            description={
              appliedSearch || status || layoutCode
                ? "Altere os filtros para ampliar a busca."
                : "As importações concluídas aparecerão aqui."
            }
            action={
              appliedSearch || status || layoutCode ? (
                <button
                  className="button button-secondary"
                  onClick={clearFilters}
                  type="button"
                >
                  Limpar filtros
                </button>
              ) : (
                <Link
                  className="button button-primary"
                  href="/importacoes/nova"
                >
                  Nova importação
                </Link>
              )
            }
          />
        )}
      </section>
    </>
  );
}