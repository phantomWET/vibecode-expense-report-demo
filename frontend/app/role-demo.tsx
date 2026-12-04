"use client";
import { useState } from "react";
import Workspace from "./workspace";
import scenarios from "../mocks/roles.json";

const roles = ["Бухгалтер", ...scenarios.map(item => item.role)];

export default function RoleDemo({mock}: {mock: boolean}) {
  const [role, setRole] = useState(-1);
  const [result, setResult] = useState(false);
  const scenario = scenarios[role];

  function chooseRole(next: number) {
    setRole(next);
    setResult(false);
  }

  return <div className="product-shell">
    <aside className="role-bar" aria-label="Сценарии VoiceOS">
      <fieldset className="role-selector">
        <legend>Сценарии VoiceOS</legend>
        <div className="role-options">
          {roles.map((name, index) => <label key={name}>
            <input type="radio" name="presentation-role" value={index - 1}
              checked={role === index - 1} onChange={() => chooseRole(index - 1)} />
            <span>{name}</span>
          </label>)}
        </div>
      </fieldset>
      <div className="mobile-roles">
        <label htmlFor="mobile-role">Сценарий VoiceOS</label>
        <select id="mobile-role" value={role} onChange={event => chooseRole(Number(event.target.value))}>
          {roles.map((name, index) => <option value={index - 1} key={name}>{name}</option>)}
        </select>
      </div>
    </aside>

    <div className="role-content">
      <div hidden={!!scenario}><Workspace mock={mock} paused={!!scenario} /></div>
      {scenario && <main key={scenario.role}>
        <header className="hero">
          <div><h1>{scenario.title}</h1><p>{scenario.role}</p></div>
          <span className="status">Демосценарий · вымышленные данные</span>
        </header>
        <div className="workspace">
          <section className="panel" aria-labelledby="role-command">
            <h2 id="role-command">Пример команды</h2>
            <div className="waiting">
              <blockquote>«{scenario.command}»</blockquote>
              {!result && <button type="button" onClick={() => { setResult(true); document.getElementById("role-response")?.focus(); }}>Показать пример ответа</button>}
            </div>
          </section>
          <section className="panel output-panel" aria-labelledby="role-response">
            <h2 id="role-response" tabIndex={-1}>Результат</h2>
            <span className="sr-only" role="status">{result ? scenario.summary : ""}</span>
            {result ? <div className="report-body">
              <div className="totals"><strong>{scenario.summary}</strong></div>
              <div className="table-wrap" role="region" aria-label={scenario.title} tabIndex={0}>
                <table>
                  <thead><tr>{scenario.headers.map(header => <th key={header} scope="col">{header}</th>)}</tr></thead>
                  <tbody>{scenario.rows.map(row => <tr key={JSON.stringify(row)}>{row.map((cell, index) =>
                    <td key={index}>{cell}</td>)}</tr>)}</tbody>
                </table>
              </div>
            </div> : <p className="waiting">Запустите пример команды, чтобы увидеть результат.</p>}
          </section>
        </div>
      </main>}
    </div>
  </div>;
}
