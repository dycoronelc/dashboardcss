import { cn } from "@/lib/utils";

import { APP_BRAND } from "@/config/navigation";



const LOGO_ON_LIGHT = "/logo-fondo-blanco.png";

const LOGO_ON_DARK = "/logo-fondo-azul.png";



type BrandLogoProps = {

  variant?: "sidebar" | "auth" | "compact" | "header";

  className?: string;

};



export function BrandLogo({ variant = "sidebar", className }: BrandLogoProps) {

  const compact = variant === "compact";

  const onDark = variant === "auth";

  const header = variant === "header";



  if (compact) {

    return (

      <img

        src={LOGO_ON_LIGHT}

        alt="Caja de Seguro Social"

        className={cn("h-9 w-9 object-contain", className)}

      />

    );

  }



  if (header) {

    return (

      <img

        src={LOGO_ON_LIGHT}

        alt="Caja de Seguro Social de Panamá"

        className={cn("h-9 w-auto max-w-[140px] object-contain", className)}

      />

    );

  }



  if (onDark) {

    return (

      <div className={cn("space-y-3", className)}>

        <img
          src={LOGO_ON_DARK}
          alt="Caja de Seguro Social de Panamá"
          className="h-auto w-full max-w-[240px] object-contain drop-shadow-sm"
          style={{ backgroundColor: "#0050A9" }}
        />

        <p className="font-display text-sm font-semibold text-white/95">{APP_BRAND.subtitle}</p>

      </div>

    );

  }



  return (

    <div className={cn("flex flex-col items-center gap-2", className)}>

      <img

        src={LOGO_ON_LIGHT}

        alt="Caja de Seguro Social de Panamá"

        className="h-auto w-full max-w-[190px] object-contain"

      />

      {!compact && (

        <p className="text-center text-[10px] font-medium uppercase tracking-wide text-css-navy/70">

          {APP_BRAND.shortTitle}

        </p>

      )}

    </div>

  );

}


