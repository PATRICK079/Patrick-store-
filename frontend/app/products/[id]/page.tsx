import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { cache } from "react";
import { money, ProductCard, type Product } from "../../product-card";
import { storeFetch } from "../../store-api";

type Props = { params: Promise<{ id: string }> };
type ProductDetails = { product: Product; related: Product[] };

const readDetails = cache(async (id: string): Promise<ProductDetails | null> => {
  if (!/^[1-9][0-9]*$/.test(id) || Number(id) > 2_147_483_647) notFound();
  const response = await storeFetch(`/products/${id}`).catch(() => null);
  if (response?.status === 404) notFound();
  if (!response?.ok) return null;
  return response.json();
});

export async function generateMetadata({ params }: Props) {
  const details = await readDetails((await params).id);
  return { title: details ? `${details.product.name} | Patrick Store` : "Product details | Patrick Store" };
}

export default async function ProductPage({ params }: Props) {
  const details = await readDetails((await params).id);
  if (!details) {
    return (
      <main className="container product-page">
        <h1>Product details are temporarily unavailable</h1>
        <Link className="back-link" href="/#catalog">Back to products</Link>
      </main>
    );
  }
  const { product, related } = details;
  const categoryUrl = `/?${new URLSearchParams({ category: product.category })}#catalog`;

  return (
    <main className="container product-page">
      <nav className="product-breadcrumb" aria-label="Breadcrumb">
        <Link href="/#catalog">Shop</Link>
        <span aria-hidden="true">/</span>
        <Link href={categoryUrl}>{product.category}</Link>
        <span aria-hidden="true">/</span>
        <span aria-current="page">{product.name}</span>
      </nav>
      <section className="product-view" aria-labelledby="product-title">
        <div className="product-view-image">
          {product.image_path && <Image src={product.image_path} alt={product.name} width={600} height={600} preload unoptimized />}
        </div>
        <div className="product-summary">
          <Link className="product-category" href={categoryUrl}>{product.category}</Link>
          <h1 id="product-title">{product.name}</h1>
          <p className="detail-price">{money.format(Number(product.price))}</p>
          <dl className="detail-availability">
            <dt>Availability</dt>
            <dd className={product.quantity > 0 ? "stock" : "stock sold-out"}>
              {product.quantity > 0 ? `${product.quantity} in stock` : "Sold out"}
            </dd>
          </dl>
          <Link className="back-link" href={categoryUrl}>Browse {product.category} →</Link>
        </div>
      </section>
      {related.length > 0 && (
        <section className="related-products" aria-labelledby="related-title">
          <h2 id="related-title">More in {product.category}</h2>
          <ul className="products">
            {related.map((item) => <ProductCard key={item.id} product={item} />)}
          </ul>
        </section>
      )}
    </main>
  );
}
