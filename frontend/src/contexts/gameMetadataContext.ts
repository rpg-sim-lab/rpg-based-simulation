import { createContext } from 'react';
import type { GameMetadata } from '@/types/metadata';

// The context object lives in its own module so that MetadataContext.tsx exports only its
// provider component (react-refresh/only-export-components) and useMetadata.ts only its hook.
export const MetadataContext = createContext<GameMetadata | null>(null);
