"use client";

import { createContext, useContext } from "react";
import type { Locale } from "./content";

export const LocaleContext = createContext<Locale>("fa");
export const useLocale = () => useContext(LocaleContext);
