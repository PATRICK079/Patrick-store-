import Image from "next/image";
import Link from "next/link";
import { readCatalog } from "./store-api";

import { ProductCard, type Product } from "./product-card";

const pageSize = 12;

export default async function Storefront({
  searchParams,
}: {
  searchParams: Promise<{ q?: string | string[]; category?: string | string[]; page?: string | string[] }>;
}) {
  const filters = await searchParams;
  const q = typeof filters.q === "string" ? filters.q.slice(0, 200).trim() : "";
  const category = typeof filters.category === "string" ? filters.category.slice(0, 100) : "";
  const requestedPage = typeof filters.page === "string" && /^\d+$/.test(filters.page) ? Number(filters.page) : 1;
  const query = new URLSearchParams({ q, category });
  if (Number.isSafeInteger(requestedPage) && requestedPage > 1) query.set("page", String(requestedPage));
  const [products, categories] = await Promise.allSettled([
    readCatalog<Product[]>("/products?" + query),
    readCatalog<string[]>("/categories"),
  ]);
  const results = products.status === "fulfilled" ? products.value : [];
  const pageCount = Math.ceil(results.length / pageSize);
  const page = Math.min(Math.max(1, requestedPage), Math.max(1, pageCount));
  const visible = results.slice((page - 1) * pageSize, page * pageSize);

  function catalogUrl(nextCategory: string, nextPage = 1) {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (nextCategory) params.set("category", nextCategory);
    if (nextPage > 1) params.set("page", String(nextPage));
    const search = params.toString();
    return (search ? "/?" + search : "/") + "#catalog";
  }

  return (
    <main className="container storefront">
      <section className="hero">
        <div className="hero-content">
          <h1>Discover your next favorite product.</h1>
          <p>Electronics, accessories and everyday essentials.</p>
          <Link className="button" href="#catalog">Browse products <span aria-hidden="true">↗</span></Link>
        </div>
        <div className="hero-image" aria-hidden="true">
          <Image src="/products/featured-1.webp" alt="" width={500} height={500} preload unoptimized />
        </div>
      </section>
      <section id="catalog" aria-labelledby="catalog-title">
        <div className="catalog-heading">
          <div>
            <h2 id="catalog-title">{q ? "Search results" : category || "Shop all products"}</h2>
            {products.status === "fulfilled" && <p>{results.length} {results.length === 1 ? "product" : "products"}</p>}
          </div>
          <form className="search-form" action="/#catalog" role="search">
            <input aria-label="Search products" name="q" type="search" placeholder="Search products" defaultValue={q} maxLength={200} />
            {category && <input type="hidden" name="category" value={category} />}
            <button className="button" type="submit">Search</button>
          </form>
        </div>
        {categories.status === "fulfilled" && (
          <nav className="categories" aria-label="Product categories">
            {["", ...categories.value].map((name) => (
              <Link key={name} className="category-tab" href={catalogUrl(name)} aria-current={category === name ? "true" : undefined}>{name || "All products"}</Link>
            ))}
          </nav>
        )}
        {products.status === "rejected" ? <p role="alert">The catalog is temporarily unavailable.</p> :
          results.length === 0 ? <div className="empty-state"><p>No products match your search.</p><Link href="/#catalog">Clear filters</Link></div> :
          <ul className="products">
            {visible.map((product) => <ProductCard key={product.id} product={product} />)}
          </ul>
        }
        {pageCount > 1 && (
          <nav className="pagination" aria-label="Catalog pages">
            {page > 1 && <Link prefetch={page === 3 ? false : null} href={catalogUrl(category, page - 1)}>← Previous</Link>}
            <span>Page {page} of {pageCount}</span>
            {page < pageCount && <Link prefetch={page === 1 ? false : null} href={catalogUrl(category, page + 1)}>Next →</Link>}
          </nav>
        )}
      </section>
    </main>
  );
}
