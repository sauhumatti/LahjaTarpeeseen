-- Enable the vector extension for similarity search
create extension if not exists vector;

-- Create managed gift tags table
create table if not exists managed_gift_tags (
  id serial primary key,
  tag_name text unique not null,
  created_at timestamp with time zone default timezone('utc'::text, now()) not null
);

-- Create index for faster lookups
create index if not exists managed_gift_tags_name_idx on managed_gift_tags(tag_name);

-- Function to insert default gift tags if the table is empty
create or replace function insert_default_gift_tags()
returns void as $$
declare
  tag_count integer;
begin
  select count(*) into tag_count from managed_gift_tags;

  if tag_count = 0 then
    insert into managed_gift_tags (tag_name) values
      ('Joululahjat'),
      ('Ystävänpäivälahjat'),
      ('Äitienpäivälahjat'),
      ('Isänpäivälahjat'),
      ('Syntymäpäivälahjat'),
      ('Häälahjat'),
      ('Vuosipäivälahjat'),
      ('Valmistujaislahjat'),
      ('Tupaantuliaislahjat'),
      ('Vauvajuhlalahjat'),
      ('Eläkelahjat'),
      ('Lahjat naisille'),
      ('Lahjat miehille'),
      ('Lahjat lapsille')
    on conflict (tag_name) do nothing;
  end if;
end;
$$ language plpgsql;

-- Function to create tables and set up vector search
create or replace function create_gift_shop_tables()
returns void as $$
begin
  -- Create products table if it doesn't exist
  create table if not exists products (
    id serial primary key,
    name text,
    price float,
    description text,
    features jsonb,
    category text,
    category_keywords jsonb,  -- Store array of category keywords
    url text unique,
    image_url text,
    image_path text,
    affiliate_url text,
    domain text,
    tags jsonb,
    embedding vector(768)  -- 768 dimensions for text-embedding-004
  );

  -- Add category_keywords column if it doesn't exist (for existing installations)
  do $$
  begin
    if not exists (
      select 1 from information_schema.columns
      where table_name = 'products' and column_name = 'category_keywords'
    ) then
      alter table products add column category_keywords jsonb;
    end if;
  end $$;
  
  -- Create indices
  create index if not exists products_url_idx on products(url);
  create index if not exists products_domain_idx on products(domain);
  create index if not exists products_category_idx on products(category);
  
  -- Create a vector index for similarity search
  create index if not exists products_embedding_idx on products 
  using ivfflat (embedding vector_cosine_ops)
  with (lists = 100);
end;
$$ language plpgsql;

-- Function to perform vector similarity search
-- Create vector similarity search function with explicit type casting
create or replace function match_products(
  query_embedding vector(768),
  match_count int
)
returns table (
  id bigint,
  name text,
  description text,
  category text,
  url text,
  image_path text,
  similarity float
)
language plpgsql
as $$
begin
  return query
  select
    p.id::bigint,
    p.name::text,
    p.description::text,
    p.category::text,
    p.url::text,
    p.image_path::text,
    (1 - (p.embedding <=> query_embedding))::float as similarity
  from products p
  where p.embedding is not null
  order by p.embedding <=> query_embedding
  limit match_count;
end;
$$;

-- Create an index to optimize vector searches
create index if not exists products_embedding_idx
on products using ivfflat (embedding vector_cosine_ops)
with (lists = 100);

-- Function to set up vector search functionality
create or replace function setup_vector_search()
returns void as $$
begin
  -- Enable the vector extension
  create extension if not exists vector;
  
  -- Create the vector similarity function if it doesn't exist
  if not exists (select 1 from pg_proc where proname = 'match_products') then
    execute $func$
      create or replace function match_products(
        query_embedding vector(768),
        match_count int
      )
      returns table (
        id bigint,
        name text,
        description text,
        category text,
        url text,
        image_path text,
        similarity float
      )
      language plpgsql
      as $f$
      begin
        return query
        select
          p.id,
          p.name,
          p.description,
          p.category,
          p.url,
          p.image_path,
          1 - (p.embedding <=> query_embedding) as similarity
        from products p
        where p.embedding is not null
        order by similarity desc
        limit match_count;
      end;
      $f$;
    $func$;
  end if;
end;
$$ language plpgsql;

-- Run the setup
select create_gift_shop_tables();
select setup_vector_search();
select insert_default_gift_tags();