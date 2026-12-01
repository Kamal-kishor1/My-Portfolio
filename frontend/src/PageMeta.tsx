import { useEffect, useState } from "react";
import { Helmet } from "react-helmet-async";
import { getHomepagePhoto, type HomepagePhoto } from "../lib/api";

let defaultImageRequest: Promise<HomepagePhoto | null> | null = null;

function loadDefaultImage(): Promise<HomepagePhoto | null> {
  if (!defaultImageRequest) {
    defaultImageRequest = getHomepagePhoto().catch(() => null);
  }
  return defaultImageRequest;
}

export default function PageMeta({
  title,
  description = "Software engineer focused on backend systems, practical AI, and reliable applications.",
  datePublished,
  ogImageUrl,
  ogImageAlt,
}: {
  title: string;
  description?: string;
  datePublished?: string | null;
  ogImageUrl?: string | null;
  ogImageAlt?: string | null;
}) {
  const [defaultImage, setDefaultImage] = useState<HomepagePhoto | null>(null);

  useEffect(() => {
    if (ogImageUrl) return;
    let active = true;
    void loadDefaultImage().then((image) => {
      if (active) setDefaultImage(image);
    });
    return () => { active = false; };
  }, [ogImageUrl]);

  const canonicalUrl = typeof window === "undefined"
    ? undefined
    : new URL(window.location.pathname, window.location.origin).href;
  const imageUrl = ogImageUrl || defaultImage?.url;
  const absoluteImageUrl = imageUrl && typeof window !== "undefined"
    ? new URL(imageUrl, window.location.origin).href
    : undefined;
  const imageAlt = ogImageAlt || defaultImage?.alt_text;

  return (
    <Helmet>
      <title>{title}</title>
      <meta name="description" content={description} />
      {canonicalUrl && <link rel="canonical" href={canonicalUrl} />}
      <meta property="og:type" content={datePublished ? "article" : "website"} />
      {canonicalUrl && <meta property="og:url" content={canonicalUrl} />}
      <meta property="og:title" content={title} />
      <meta property="og:description" content={description} />
      {absoluteImageUrl && <meta property="og:image" content={absoluteImageUrl} />}
      {absoluteImageUrl && imageAlt && <meta property="og:image:alt" content={imageAlt} />}
      {datePublished && <>
        <meta property="article:published_time" content={datePublished} />
        <meta itemProp="datePublished" content={datePublished} />
      </>}
      <meta name="twitter:card" content={absoluteImageUrl ? "summary_large_image" : "summary"} />
      <meta name="twitter:title" content={title} />
      <meta name="twitter:description" content={description} />
      {absoluteImageUrl && <meta name="twitter:image" content={absoluteImageUrl} />}
    </Helmet>
  );
}
