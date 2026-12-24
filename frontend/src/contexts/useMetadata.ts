import { useContext } from 'react';
import type { GameMetadata } from '@/types/metadata';
import { MetadataContext } from './gameMetadataContext';

export function useMetadata(): GameMetadata {
  const ctx = useContext(MetadataContext);
  if (!ctx) throw new Error('useMetadata must be used within MetadataProvider');
  return ctx;
}
