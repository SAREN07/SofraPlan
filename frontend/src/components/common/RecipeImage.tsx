import { useState } from 'react';
import PlateMark from './PlateMark';

function slug(title: string): string {
  return title
    .toLocaleLowerCase('tr-TR')
    .replace(/ı/g, 'i')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');
}



const availableImages = new Set<string>(["etsiz-kuru-fasulye.webp","ezogelin-corbasi.webp","mercimek-corbasi.webp","mercimek-koftesi.webp","nohut-yemegi.webp","yayla-corbasi.webp","zeytinyagli-taze-fasulye.webp"]);

interface Props {
  title: string;
  className?: string;
}

export default function RecipeImage({
  title,
  className = '',
}: Props) {
  const [failed, setFailed] = useState(false);
  const filename = `${slug(title)}.webp`;


  return (
    <div className={`relative overflow-hidden rounded-lg bg-primary-soft ${className}`}>
      {availableImages.has(filename) && !failed ? (
        <img
          src={`${import.meta.env.BASE_URL}recipes/${filename}`}
          alt={title}
          loading="lazy"
          decoding="async"
          className="absolute inset-0 h-full w-full object-cover"
          onError={() => setFailed(true)}
        />
      ) : (
        <div className="absolute inset-0 flex items-center justify-center">
          <PlateMark className="h-2/3 w-2/3 max-w-32" />
        </div>
      )}
    </div>
  );
}