import "react";

// Variáveis CSS usadas em style={{ ... }}: tipadas aqui para não precisar de cast nos componentes
declare module "react" {
  interface CSSProperties {
    "--stagger"?: number;
    "--toast-exit"?: string;
  }
}
