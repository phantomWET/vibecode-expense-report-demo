"use client";
import { useEffect, useRef, useState, type FormEvent } from "react";
import fixture from "../mocks/finance.json";

type Register = { id: string; name: string; row_count: number };
type Report = typeof fixture.report;
type State = { files: Register[]; report: Report | null };
const api = (process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const month = (value: string) => new Intl.DateTimeFormat("ru", { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(value + "-01T00:00:00Z"));
const amount = (value: string) => {
  const [whole, fraction = "00"] = value.split(".");
  return new Intl.NumberFormat("ru-RU").format(BigInt(whole)) + "," + fraction.padEnd(2, "0");
};

async function checked(response: Response) {
  if (response.ok) return response;
  const body = await response.json().catch(() => null);
  throw new Error(body?.error?.message || "Сервер не смог выполнить запрос.");
}

export default function Workspace({mock, paused = false}: {mock: boolean; paused?: boolean}) {
  const [state, setState] = useState<State>(mock ? {files: fixture.files, report: null} : {files: [], report: null});
  const [selected, setSelected] = useState<File[]>([]);
  const [busy, setBusy] = useState(false);
  const [connected, setConnected] = useState<boolean | null>(mock ? true : null);
  const [error, setError] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const uploading = useRef(false);
  const revision = useRef(0);

  useEffect(() => {
    if (mock || paused) return;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    let controller: AbortController | undefined;
    async function poll() {
      const current = revision.current;
      if (!uploading.current) {
        controller = new AbortController();
        try {
          const response = await checked(await fetch(api + "/api/state", {
            cache: "no-store", signal: AbortSignal.any([controller.signal, AbortSignal.timeout(3000)]),
          }));
          const next: State = await response.json();
          if (active && current === revision.current) {
            setState(next);
            setConnected(true);
          }
        } catch {
          if (active && current === revision.current) setConnected(false);
        }
      }
      if (active) timer = setTimeout(poll, 600);
    }
    void poll();
    return () => { active = false; clearTimeout(timer); controller?.abort(); };
  }, [mock, paused]);

  async function upload(event: FormEvent) {
    event.preventDefault();
    if (!selected.length || uploading.current) return;
    if (selected.some(file => !file.name.toLowerCase().endsWith(".csv"))) {
      setError("Выберите файлы CSV."); return;
    }
    uploading.current = true;
    revision.current++;
    setBusy(true);
    setError("");
    try {
      if (mock) {
        setState({files: selected.map((file, i) => ({id: String(i), name: file.name, row_count: fixture.files[i % fixture.files.length].row_count})), report: null});
      } else {
        const body = new FormData();
        selected.forEach(file => body.append("files", file));
        const response = await checked(await fetch(api + "/api/batch", {method: "POST", body, signal: AbortSignal.timeout(15000)}));
        setState(await response.json());
        setConnected(true);
      }
      setSelected([]);
      if (input.current) input.current.value = "";
    } catch (reason) {
      setError(reason instanceof TypeError ? "Сервер недоступен. Проверьте подключение и повторите загрузку." :
        reason instanceof Error ? reason.message : "Загрузка не удалась.");
    } finally { uploading.current = false; setBusy(false); }
  }

  async function download() {
    setError("");
    try {
      let blob: Blob;
      if (mock) {
        const csv = ["department,category,total,currency", ...fixture.report.groups.map(group => [group.department, group.category, group.total, fixture.report.currency].join(","))].join("\r\n");
        blob = new Blob([csv], {type: "text/csv;charset=utf-8"});
      } else {
        blob = await (await checked(await fetch(api + "/api/report.csv", {cache: "no-store", signal: AbortSignal.timeout(10000)}))).blob();
      }
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "expenses-" + (state.report?.month || "report") + ".csv";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (reason) {
      setError(reason instanceof TypeError ? "Не удалось связаться с сервером для скачивания." :
        reason instanceof Error ? reason.message : "Не удалось скачать отчёт.");
    }
  }

  const report = state.report;
  const maxGroup = report?.groups.reduce((max, group) => Math.max(max, Math.abs(Number(group.total))), 0) || 0;
  return <main>
    <header className="hero">
      <div><h1>Отчёт по расходам</h1><p>Загрузите реестры и попросите VoiceOS собрать отчёт за месяц.</p></div>
      <span className="status" role="status" data-state={connected === false ? "offline" : "ready"}>{mock ? "Тестовые данные" : connected === null ? "Подключаемся…" : connected ? "API подключён" : "Нет связи с API"}</span>
    </header>
    <div className="workspace">
      <section className="panel" aria-labelledby="registers">
        <div className="source-head">
          <h2 id="registers">Реестры расходов</h2>
          {state.files.length > 0 && <span className="source-count" aria-label={"Файлов: " + state.files.length}>{state.files.length}</span>}
        </div>
        <form onSubmit={upload}>
          <label className="file-picker" htmlFor="files">
            <span>Выберите CSV-файлы</span>
            <small id="file-format">Можно выбрать несколько реестров</small>
            <input ref={input} id="files" type="file" accept=".csv,text/csv" multiple disabled={busy}
              aria-label="Выберите CSV-файлы" aria-describedby="file-format" onChange={event => {
                setSelected(Array.from(event.target.files || [])); setError("");
              }} />
          </label>
          {selected.length > 0 && <ul className="upload-queue" aria-label="Файлы к загрузке">
            {selected.map((file, index) => <li key={JSON.stringify([file.name, index])}>{file.name}</li>)}
          </ul>}
          <button type="submit" disabled={!selected.length || busy}>{busy ? "Загрузка…" : "Загрузить реестры"}</button>
        </form>
        {error && <p className="error" role="alert">{error}</p>}
        {state.files.length ? <ul className="files" aria-label="Загруженные реестры">
          {state.files.map(file => <li key={file.id}><span className="file-mark" aria-hidden="true">CSV</span><strong>{file.name}</strong><span>Строк: {file.row_count}</span></li>)}
        </ul> : <p className="hint">Загруженные файлы появятся здесь.</p>}
      </section>
      <section className="panel output-panel" aria-labelledby="report-title">
        <div className="report-head"><h2 id="report-title">Месячный отчёт</h2>
          {report && report.groups.length > 0 && <button type="button" disabled={busy || connected === false} onClick={download}>Скачать CSV</button>}
        </div>
        <span className="sr-only" role="status">{report ? "Готов отчёт за " + month(report.month) : ""}</span>
        {report ? <div className="report-body" key={JSON.stringify(report)}>
          <div className="totals finance-summary"><div><p>{month(report.month)}</p><strong className="total"><span>{amount(report.total)}</span>{report.currency && <small>{report.currency}</small>}</strong></div>
          <dl><div><dt>Включено строк</dt><dd>{report.included_rows}</dd></div><div className="drafts"><dt>Исключено черновиков</dt><dd>{report.excluded_draft_rows}</dd></div></dl></div>
          {report.groups.length ? <div className="table-wrap" role="region" aria-label="Расходы по отделам и категориям" tabIndex={0}><table>
            <thead><tr><th scope="col">Отдел</th><th scope="col">Категория</th><th scope="col">Сумма</th></tr></thead>
            <tbody>{report.groups.map(group => <tr key={JSON.stringify([group.department, group.category])}><td>{group.department}</td><td>{group.category}</td><td className="group-amount"><span>{amount(group.total)} {report.currency}</span>
              {maxGroup > 0 && Number.isFinite(maxGroup) && <span className="group-meter" aria-hidden="true">
                <i style={{width: Math.abs(Number(group.total)) / maxGroup * 100 + "%"}} />
              </span>}
            </td></tr>)}</tbody>
          </table></div> : <p>За этот месяц нет расходов, подходящих под условия отчёта.</p>}
        </div> : <div className="waiting" aria-busy={busy}>
          <strong>{busy ? "Загружаем реестры…" : state.files.length ? "Ожидаем команду VoiceOS" : "Загрузите реестры, чтобы начать"}</strong>
          {state.files.length > 0 && !busy && <p>«Собери отчёт за ноябрь 2026 года. Только утверждённые расходы, по отделам и категориям, без имён и почты».</p>}
          {mock && !busy && <button type="button" onClick={() => setState(previous => ({...previous, report: fixture.report}))}>Показать пример отчёта</button>}
        </div>}
      </section>
    </div>
  </main>;
}
