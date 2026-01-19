--
-- PostgreSQL database dump
--

\restrict xwwwmh7qF3aEDwjuwiVEEWV7edE57R0qkqwXApU2S4Og4wy0XxhF415Z15JuAIf

-- Dumped from database version 17.7
-- Dumped by pg_dump version 17.7

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: tenant_template; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA tenant_template;


--
-- Name: tenant_test; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA tenant_test;


--
-- Name: pgcrypto; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA public;


--
-- Name: EXTENSION pgcrypto; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON EXTENSION pgcrypto IS 'cryptographic functions';


--
-- Name: clone_foreign_keys(text, text); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.clone_foreign_keys(source_schema text, target_schema text) RETURNS void
    LANGUAGE plpgsql
    AS $$
DECLARE
  fk record;
BEGIN
  FOR fk IN
    SELECT
      con.conname,
      conrelid::regclass::text AS table_name,
      confrelid::regclass::text AS ref_table,
      pg_get_constraintdef(con.oid) AS definition
    FROM pg_constraint con
    JOIN pg_namespace n ON n.oid = con.connamespace
    WHERE con.contype = 'f'
      AND n.nspname = source_schema
  LOOP
    EXECUTE format(
      'ALTER TABLE %I.%I ADD CONSTRAINT %I %s',
      target_schema,
      split_part(fk.table_name, '.', 2),
      fk.conname,
      replace(fk.definition, source_schema || '.', target_schema || '.')
    );
  END LOOP;
END;
$$;


--
-- Name: create_tenant_schema(text); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.create_tenant_schema(p_schema_name text) RETURNS void
    LANGUAGE plpgsql SECURITY DEFINER
    AS $$
DECLARE
  r RECORD;
  fk_sql text;
BEGIN
  -- Crear schema
  EXECUTE format('CREATE SCHEMA IF NOT EXISTS %I', p_schema_name);

  -- FASE A: crear tablas
  FOR r IN
    SELECT tablename
    FROM pg_tables
    WHERE schemaname = 'tenant_template'
    ORDER BY tablename
  LOOP
    EXECUTE format(
      'CREATE TABLE %I.%I (LIKE tenant_template.%I INCLUDING ALL)',
      p_schema_name,
      r.tablename,
      r.tablename
    );
  END LOOP;

  -- FASE B: recrear FOREIGN KEYS
    FOR r IN
        SELECT
            conname,
            conrelid::regclass AS table_name,
            pg_get_constraintdef(oid) AS definition
        FROM pg_constraint
        WHERE contype = 'f'
            AND connamespace = 'tenant_template'::regnamespace
    LOOP
        -- Reemplazar cualquier aparición del identificador tenant_template
        -- (con o sin comillas y con posibles prefijos) por el nuevo schema.
        -- Usamos regexp_replace para cubrir casos como tenant_template, "tenant_template",
        -- public.tenant_template, etc.
        fk_sql := regexp_replace(
            r.definition,
            '"?tenant_template"?',
            format('%I', p_schema_name),
            'g'
        );

        -- Asegurar que el nombre de la tabla destino se cite como identificador
        EXECUTE format(
            'ALTER TABLE %I.%I ADD CONSTRAINT %I %s',
            p_schema_name,
            split_part(r.table_name::text, '.', 2),
            r.conname,
            fk_sql
        );
    END LOOP;

END;
$$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: cashier_sessions; Type: TABLE; Schema: tenant_template; Owner: -
--

CREATE TABLE tenant_template.cashier_sessions (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    cashier_id uuid,
    opened_at timestamp with time zone DEFAULT now(),
    closed_at timestamp with time zone
);


--
-- Name: employees; Type: TABLE; Schema: tenant_template; Owner: -
--

CREATE TABLE tenant_template.employees (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    name text NOT NULL,
    email text,
    role text,
    created_at timestamp with time zone DEFAULT now()
);


--
-- Name: expenses; Type: TABLE; Schema: tenant_template; Owner: -
--

CREATE TABLE tenant_template.expenses (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    description text,
    amount numeric(12,2) DEFAULT 0,
    incurred_at timestamp with time zone DEFAULT now()
);


--
-- Name: insumos; Type: TABLE; Schema: tenant_template; Owner: -
--

CREATE TABLE tenant_template.insumos (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    nombre text NOT NULL,
    unidad text,
    costo numeric(12,2) DEFAULT 0,
    created_at timestamp with time zone DEFAULT now()
);


--
-- Name: mesas; Type: TABLE; Schema: tenant_template; Owner: -
--

CREATE TABLE tenant_template.mesas (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    numero integer NOT NULL,
    ubicacion text,
    created_at timestamp with time zone DEFAULT now()
);


--
-- Name: orden_items; Type: TABLE; Schema: tenant_template; Owner: -
--

CREATE TABLE tenant_template.orden_items (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    orden_id uuid NOT NULL,
    producto_id uuid,
    cantidad integer DEFAULT 1,
    precio_unitario numeric(12,2) DEFAULT 0,
    created_at timestamp with time zone DEFAULT now()
);


--
-- Name: ordenes; Type: TABLE; Schema: tenant_template; Owner: -
--

CREATE TABLE tenant_template.ordenes (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    mesa_id uuid,
    estado text DEFAULT 'open'::text,
    total numeric(12,2) DEFAULT 0,
    created_at timestamp with time zone DEFAULT now()
);


--
-- Name: payments; Type: TABLE; Schema: tenant_template; Owner: -
--

CREATE TABLE tenant_template.payments (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    orden_id uuid,
    amount numeric(12,2) DEFAULT 0,
    method text,
    created_at timestamp with time zone DEFAULT now()
);


--
-- Name: productos; Type: TABLE; Schema: tenant_template; Owner: -
--

CREATE TABLE tenant_template.productos (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    nombre text NOT NULL,
    precio numeric(12,2) DEFAULT 0,
    creado_por uuid,
    created_at timestamp with time zone DEFAULT now()
);


--
-- Name: receta_insumo; Type: TABLE; Schema: tenant_template; Owner: -
--

CREATE TABLE tenant_template.receta_insumo (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    receta_id uuid NOT NULL,
    insumo_id uuid NOT NULL,
    cantidad numeric(12,4) DEFAULT 0,
    created_at timestamp with time zone DEFAULT now()
);


--
-- Name: recetas; Type: TABLE; Schema: tenant_template; Owner: -
--

CREATE TABLE tenant_template.recetas (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    nombre text NOT NULL,
    producto_id uuid NOT NULL,
    created_at timestamp with time zone DEFAULT now()
);


--
-- Name: employees; Type: TABLE; Schema: tenant_test; Owner: -
--

CREATE TABLE tenant_test.employees (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    name text NOT NULL,
    email text,
    role text,
    created_at timestamp with time zone DEFAULT now()
);


--
-- Name: productos; Type: TABLE; Schema: tenant_test; Owner: -
--

CREATE TABLE tenant_test.productos (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    nombre text NOT NULL,
    precio numeric(12,2) DEFAULT 0,
    creado_por uuid,
    created_at timestamp with time zone DEFAULT now()
);


--
-- Name: recetas; Type: TABLE; Schema: tenant_test; Owner: -
--

CREATE TABLE tenant_test.recetas (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    nombre text NOT NULL,
    producto_id uuid NOT NULL,
    created_at timestamp with time zone DEFAULT now()
);


--
-- Data for Name: cashier_sessions; Type: TABLE DATA; Schema: tenant_template; Owner: -
--

COPY tenant_template.cashier_sessions (id, cashier_id, opened_at, closed_at) FROM stdin;
\.


--
-- Data for Name: employees; Type: TABLE DATA; Schema: tenant_template; Owner: -
--

COPY tenant_template.employees (id, name, email, role, created_at) FROM stdin;
\.


--
-- Data for Name: expenses; Type: TABLE DATA; Schema: tenant_template; Owner: -
--

COPY tenant_template.expenses (id, description, amount, incurred_at) FROM stdin;
\.


--
-- Data for Name: insumos; Type: TABLE DATA; Schema: tenant_template; Owner: -
--

COPY tenant_template.insumos (id, nombre, unidad, costo, created_at) FROM stdin;
\.


--
-- Data for Name: mesas; Type: TABLE DATA; Schema: tenant_template; Owner: -
--

COPY tenant_template.mesas (id, numero, ubicacion, created_at) FROM stdin;
\.


--
-- Data for Name: orden_items; Type: TABLE DATA; Schema: tenant_template; Owner: -
--

COPY tenant_template.orden_items (id, orden_id, producto_id, cantidad, precio_unitario, created_at) FROM stdin;
\.


--
-- Data for Name: ordenes; Type: TABLE DATA; Schema: tenant_template; Owner: -
--

COPY tenant_template.ordenes (id, mesa_id, estado, total, created_at) FROM stdin;
\.


--
-- Data for Name: payments; Type: TABLE DATA; Schema: tenant_template; Owner: -
--

COPY tenant_template.payments (id, orden_id, amount, method, created_at) FROM stdin;
\.


--
-- Data for Name: productos; Type: TABLE DATA; Schema: tenant_template; Owner: -
--

COPY tenant_template.productos (id, nombre, precio, creado_por, created_at) FROM stdin;
\.


--
-- Data for Name: receta_insumo; Type: TABLE DATA; Schema: tenant_template; Owner: -
--

COPY tenant_template.receta_insumo (id, receta_id, insumo_id, cantidad, created_at) FROM stdin;
\.


--
-- Data for Name: recetas; Type: TABLE DATA; Schema: tenant_template; Owner: -
--

COPY tenant_template.recetas (id, nombre, producto_id, created_at) FROM stdin;
\.


--
-- Data for Name: employees; Type: TABLE DATA; Schema: tenant_test; Owner: -
--

COPY tenant_test.employees (id, name, email, role, created_at) FROM stdin;
\.


--
-- Data for Name: productos; Type: TABLE DATA; Schema: tenant_test; Owner: -
--

COPY tenant_test.productos (id, nombre, precio, creado_por, created_at) FROM stdin;
\.


--
-- Data for Name: recetas; Type: TABLE DATA; Schema: tenant_test; Owner: -
--

COPY tenant_test.recetas (id, nombre, producto_id, created_at) FROM stdin;
\.


--
-- Name: cashier_sessions cashier_sessions_pkey; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.cashier_sessions
    ADD CONSTRAINT cashier_sessions_pkey PRIMARY KEY (id);


--
-- Name: employees employees_email_key; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.employees
    ADD CONSTRAINT employees_email_key UNIQUE (email);


--
-- Name: employees employees_pkey; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.employees
    ADD CONSTRAINT employees_pkey PRIMARY KEY (id);


--
-- Name: expenses expenses_pkey; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.expenses
    ADD CONSTRAINT expenses_pkey PRIMARY KEY (id);


--
-- Name: insumos insumos_pkey; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.insumos
    ADD CONSTRAINT insumos_pkey PRIMARY KEY (id);


--
-- Name: mesas mesas_numero_unique; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.mesas
    ADD CONSTRAINT mesas_numero_unique UNIQUE (numero);


--
-- Name: mesas mesas_pkey; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.mesas
    ADD CONSTRAINT mesas_pkey PRIMARY KEY (id);


--
-- Name: orden_items orden_items_pkey; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.orden_items
    ADD CONSTRAINT orden_items_pkey PRIMARY KEY (id);


--
-- Name: ordenes ordenes_pkey; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.ordenes
    ADD CONSTRAINT ordenes_pkey PRIMARY KEY (id);


--
-- Name: payments payments_pkey; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.payments
    ADD CONSTRAINT payments_pkey PRIMARY KEY (id);


--
-- Name: productos productos_pkey; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.productos
    ADD CONSTRAINT productos_pkey PRIMARY KEY (id);


--
-- Name: receta_insumo receta_insumo_pkey; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.receta_insumo
    ADD CONSTRAINT receta_insumo_pkey PRIMARY KEY (id);


--
-- Name: recetas recetas_pkey; Type: CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.recetas
    ADD CONSTRAINT recetas_pkey PRIMARY KEY (id);


--
-- Name: employees employees_email_key; Type: CONSTRAINT; Schema: tenant_test; Owner: -
--

ALTER TABLE ONLY tenant_test.employees
    ADD CONSTRAINT employees_email_key UNIQUE (email);


--
-- Name: employees employees_pkey; Type: CONSTRAINT; Schema: tenant_test; Owner: -
--

ALTER TABLE ONLY tenant_test.employees
    ADD CONSTRAINT employees_pkey PRIMARY KEY (id);


--
-- Name: productos productos_pkey; Type: CONSTRAINT; Schema: tenant_test; Owner: -
--

ALTER TABLE ONLY tenant_test.productos
    ADD CONSTRAINT productos_pkey PRIMARY KEY (id);


--
-- Name: recetas recetas_pkey; Type: CONSTRAINT; Schema: tenant_test; Owner: -
--

ALTER TABLE ONLY tenant_test.recetas
    ADD CONSTRAINT recetas_pkey PRIMARY KEY (id);


--
-- Name: cashier_sessions cashier_sessions_cashier_id_fkey; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.cashier_sessions
    ADD CONSTRAINT cashier_sessions_cashier_id_fkey FOREIGN KEY (cashier_id) REFERENCES tenant_template.employees(id) ON DELETE SET NULL;


--
-- Name: cashier_sessions fk_cashier_employee; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.cashier_sessions
    ADD CONSTRAINT fk_cashier_employee FOREIGN KEY (cashier_id) REFERENCES tenant_template.employees(id) ON DELETE SET NULL;


--
-- Name: orden_items fk_oi_orden; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.orden_items
    ADD CONSTRAINT fk_oi_orden FOREIGN KEY (orden_id) REFERENCES tenant_template.ordenes(id) ON DELETE CASCADE;


--
-- Name: orden_items fk_oi_producto; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.orden_items
    ADD CONSTRAINT fk_oi_producto FOREIGN KEY (producto_id) REFERENCES tenant_template.productos(id) ON DELETE SET NULL;


--
-- Name: ordenes fk_orden_mesa; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.ordenes
    ADD CONSTRAINT fk_orden_mesa FOREIGN KEY (mesa_id) REFERENCES tenant_template.mesas(id) ON DELETE SET NULL;


--
-- Name: payments fk_payment_orden; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.payments
    ADD CONSTRAINT fk_payment_orden FOREIGN KEY (orden_id) REFERENCES tenant_template.ordenes(id) ON DELETE SET NULL;


--
-- Name: productos fk_producto_creador; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.productos
    ADD CONSTRAINT fk_producto_creador FOREIGN KEY (creado_por) REFERENCES tenant_template.employees(id) ON DELETE SET NULL;


--
-- Name: recetas fk_receta_producto; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.recetas
    ADD CONSTRAINT fk_receta_producto FOREIGN KEY (producto_id) REFERENCES tenant_template.productos(id) ON DELETE CASCADE;


--
-- Name: receta_insumo fk_ri_insumo; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.receta_insumo
    ADD CONSTRAINT fk_ri_insumo FOREIGN KEY (insumo_id) REFERENCES tenant_template.insumos(id) ON DELETE CASCADE;


--
-- Name: receta_insumo fk_ri_receta; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.receta_insumo
    ADD CONSTRAINT fk_ri_receta FOREIGN KEY (receta_id) REFERENCES tenant_template.recetas(id) ON DELETE CASCADE;


--
-- Name: orden_items orden_items_orden_id_fkey; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.orden_items
    ADD CONSTRAINT orden_items_orden_id_fkey FOREIGN KEY (orden_id) REFERENCES tenant_template.ordenes(id) ON DELETE CASCADE;


--
-- Name: orden_items orden_items_producto_id_fkey; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.orden_items
    ADD CONSTRAINT orden_items_producto_id_fkey FOREIGN KEY (producto_id) REFERENCES tenant_template.productos(id) ON DELETE SET NULL;


--
-- Name: ordenes ordenes_mesa_id_fkey; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.ordenes
    ADD CONSTRAINT ordenes_mesa_id_fkey FOREIGN KEY (mesa_id) REFERENCES tenant_template.mesas(id) ON DELETE SET NULL;


--
-- Name: payments payments_orden_id_fkey; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.payments
    ADD CONSTRAINT payments_orden_id_fkey FOREIGN KEY (orden_id) REFERENCES tenant_template.ordenes(id) ON DELETE SET NULL;


--
-- Name: productos productos_creado_por_fkey; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.productos
    ADD CONSTRAINT productos_creado_por_fkey FOREIGN KEY (creado_por) REFERENCES tenant_template.employees(id) ON DELETE SET NULL;


--
-- Name: receta_insumo receta_insumo_insumo_id_fkey; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.receta_insumo
    ADD CONSTRAINT receta_insumo_insumo_id_fkey FOREIGN KEY (insumo_id) REFERENCES tenant_template.insumos(id) ON DELETE CASCADE;


--
-- Name: receta_insumo receta_insumo_receta_id_fkey; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.receta_insumo
    ADD CONSTRAINT receta_insumo_receta_id_fkey FOREIGN KEY (receta_id) REFERENCES tenant_template.recetas(id) ON DELETE CASCADE;


--
-- Name: recetas recetas_producto_id_fkey; Type: FK CONSTRAINT; Schema: tenant_template; Owner: -
--

ALTER TABLE ONLY tenant_template.recetas
    ADD CONSTRAINT recetas_producto_id_fkey FOREIGN KEY (producto_id) REFERENCES tenant_template.productos(id) ON DELETE CASCADE;


--
-- Name: SCHEMA public; Type: ACL; Schema: -; Owner: -
--

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cloudsqlsuperuser') THEN
        EXECUTE 'GRANT ALL ON SCHEMA public TO cloudsqlsuperuser';
    END IF;
END
$$;


--
-- Name: SCHEMA tenant_template; Type: ACL; Schema: -; Owner: -
--

GRANT USAGE ON SCHEMA tenant_template TO app_user;


--
-- Name: FUNCTION create_tenant_schema(p_schema_name text); Type: ACL; Schema: public; Owner: -
--

REVOKE ALL ON FUNCTION public.create_tenant_schema(p_schema_name text) FROM PUBLIC;
GRANT ALL ON FUNCTION public.create_tenant_schema(p_schema_name text) TO app_user;


--
-- Name: TABLE cashier_sessions; Type: ACL; Schema: tenant_template; Owner: -
--

GRANT SELECT ON TABLE tenant_template.cashier_sessions TO app_user;


--
-- Name: TABLE employees; Type: ACL; Schema: tenant_template; Owner: -
--

GRANT SELECT ON TABLE tenant_template.employees TO app_user;


--
-- Name: TABLE expenses; Type: ACL; Schema: tenant_template; Owner: -
--

GRANT SELECT ON TABLE tenant_template.expenses TO app_user;


--
-- Name: TABLE insumos; Type: ACL; Schema: tenant_template; Owner: -
--

GRANT SELECT ON TABLE tenant_template.insumos TO app_user;


--
-- Name: TABLE mesas; Type: ACL; Schema: tenant_template; Owner: -
--

GRANT SELECT ON TABLE tenant_template.mesas TO app_user;


--
-- Name: TABLE orden_items; Type: ACL; Schema: tenant_template; Owner: -
--

GRANT SELECT ON TABLE tenant_template.orden_items TO app_user;


--
-- Name: TABLE ordenes; Type: ACL; Schema: tenant_template; Owner: -
--

GRANT SELECT ON TABLE tenant_template.ordenes TO app_user;


--
-- Name: TABLE payments; Type: ACL; Schema: tenant_template; Owner: -
--

GRANT SELECT ON TABLE tenant_template.payments TO app_user;


--
-- Name: TABLE productos; Type: ACL; Schema: tenant_template; Owner: -
--

GRANT SELECT ON TABLE tenant_template.productos TO app_user;


--
-- Name: TABLE receta_insumo; Type: ACL; Schema: tenant_template; Owner: -
--

GRANT SELECT ON TABLE tenant_template.receta_insumo TO app_user;


--
-- Name: TABLE recetas; Type: ACL; Schema: tenant_template; Owner: -
--

GRANT SELECT ON TABLE tenant_template.recetas TO app_user;


--
-- PostgreSQL database dump complete
--

\unrestrict xwwwmh7qF3aEDwjuwiVEEWV7edE57R0qkqwXApU2S4Og4wy0XxhF415Z15JuAIf

