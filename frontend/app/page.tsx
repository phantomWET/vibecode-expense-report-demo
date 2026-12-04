import Workspace from "./workspace";
export default function Page() {
  return <Workspace mock={process.env.USE_MOCKS === "true"} />;
}
