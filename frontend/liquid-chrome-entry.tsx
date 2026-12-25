import React from "react";
import { createRoot } from "react-dom/client";
import { LiquidChromeHero } from "@/components/ui/liquid-chrome-hero";

const rootElement = document.getElementById("liquid-chrome-hero-root");

if (rootElement) {
  const data = rootElement.dataset;

  createRoot(rootElement).render(
    <React.StrictMode>
      <LiquidChromeHero
        catalogUrl={data.catalogUrl || "/catalogo/"}
        storeUrl={data.storeUrl || "/nuestra-tienda/"}
        logoUrl={data.logoUrl || "/static/img/logo_modas_laura-480.webp"}
      />
    </React.StrictMode>
  );
}
