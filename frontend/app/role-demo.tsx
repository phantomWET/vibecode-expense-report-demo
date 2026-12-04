"use client";
import { useState } from "react";
import Workspace from "./workspace";
import scenarios from "../mocks/roles.json";

export default function RoleDemo({mock}: {mock: boolean}) {
  const [role, setRole] = useState(-1);
  const [result, setResult] = useState(false);
  const scenario = scenarios[role];

  return <>
    <div className="role-bar">
      <fieldset className="role-selector">
        <legend>Сценарии VoiceOS</legend>
        <div className="role-options">
          {["Бухгалтер", ...scenarios.map(item => item.role)].map((name, index) => (
            <label key={name}>
              <input type="radio" name="presentation-role" value={index - 1}
                checked={role === index - 1}
                onChange={() => { setRole(index - 1); setResult(false); }} />
              <span>{name}</span>
            </label>
          ))}
        </div>
      </fieldset>
    </div>
    <div hidden={!!scenario}><Workspace mock={mock} paused={!!scenario} /></div>
    {scenario && <main key={scenario.role}>
      <header className="hero">
        <div><h1>{scenario.role}</h1><p>{scenario.title}</p></div>
        <span className="status">Демосценарий · вымышленные данные</span>
      </header>
      <div className="workspace">
        <section className="panel" aria-labelledby="role-command">
          <h2 id="role-command">Пример команды</h2>
          <div className="waiting">
            <blockquote>«{scenario.command}»</blockquote>
            <button type="button" onClick={() => setResult(true)} disabled={result}>Показать пример ответа</button>
          </div>
        </section>
        <section className="panel" aria-labelledby="role-response">
          <h2 id="role-response">Результат</h2>
          <span className="sr-only" role="status">{result ? scenario.summary : ""}</span>
          {result ? <div className="report-body">
            <div className="totals"><strong>{scenario.summary}</strong></div>
            <div className="table-wrap" role="region" aria-label={scenario.title} tabIndex={0}>
              <table>
                <thead><tr>{scenario.headers.map(header => <th key={header} scope="col">{header}</th>)}</tr></thead>
                <tbody>{scenario.rows.map(row => <tr key={JSON.stringify(row)}>{row.map((cell, index) => <td key={index}>{cell}</td>)}</tr>)}</tbody>
              </table>
            </div>
          </div> : <p className="waiting">Здесь появится пример результата для выбранной роли.</p>}
        </section>
      </div>
    </main>}
  </>;
}
