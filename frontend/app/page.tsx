import RoleDemo from "./role-demo";
export default function Page() {
  return <RoleDemo mock={process.env.USE_MOCKS === "true"} />;
}
