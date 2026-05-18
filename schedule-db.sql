--
-- PostgreSQL database dump
--

\restrict A6ngTttccK1aezU5GBkH5l8PbqerQVwKCAhKMbIqENNwWNEBqnUKoVovVtcZ4vr

-- Dumped from database version 16.14 (Debian 16.14-1.pgdg13+1)
-- Dumped by pg_dump version 16.14 (Debian 16.14-1.pgdg13+1)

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

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: lessons; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.lessons (
    id integer NOT NULL,
    day character varying NOT NULL,
    period integer NOT NULL,
    group_name character varying NOT NULL,
    subject character varying NOT NULL,
    teacher character varying NOT NULL,
    room character varying NOT NULL
);


--
-- Name: lessons_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.lessons_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: lessons_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.lessons_id_seq OWNED BY public.lessons.id;


--
-- Name: rooms; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.rooms (
    id integer NOT NULL,
    number character varying NOT NULL
);


--
-- Name: rooms_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.rooms_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: rooms_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.rooms_id_seq OWNED BY public.rooms.id;


--
-- Name: student_groups; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.student_groups (
    id integer NOT NULL,
    name character varying NOT NULL
);


--
-- Name: student_groups_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.student_groups_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: student_groups_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.student_groups_id_seq OWNED BY public.student_groups.id;


--
-- Name: subjects; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.subjects (
    id integer NOT NULL,
    title character varying NOT NULL
);


--
-- Name: subjects_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.subjects_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: subjects_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.subjects_id_seq OWNED BY public.subjects.id;


--
-- Name: teachers; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.teachers (
    id integer NOT NULL,
    name character varying NOT NULL
);


--
-- Name: teachers_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.teachers_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: teachers_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.teachers_id_seq OWNED BY public.teachers.id;


--
-- Name: template_lessons; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.template_lessons (
    id integer NOT NULL,
    slot integer NOT NULL,
    day character varying NOT NULL,
    period integer NOT NULL,
    group_name character varying NOT NULL,
    subject character varying NOT NULL,
    teacher character varying NOT NULL,
    room character varying NOT NULL
);


--
-- Name: template_lessons_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.template_lessons_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: template_lessons_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.template_lessons_id_seq OWNED BY public.template_lessons.id;


--
-- Name: template_weeks; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.template_weeks (
    id integer NOT NULL,
    slot integer NOT NULL,
    week_start character varying
);


--
-- Name: template_weeks_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.template_weeks_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: template_weeks_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.template_weeks_id_seq OWNED BY public.template_weeks.id;


--
-- Name: lessons id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lessons ALTER COLUMN id SET DEFAULT nextval('public.lessons_id_seq'::regclass);


--
-- Name: rooms id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.rooms ALTER COLUMN id SET DEFAULT nextval('public.rooms_id_seq'::regclass);


--
-- Name: student_groups id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_groups ALTER COLUMN id SET DEFAULT nextval('public.student_groups_id_seq'::regclass);


--
-- Name: subjects id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.subjects ALTER COLUMN id SET DEFAULT nextval('public.subjects_id_seq'::regclass);


--
-- Name: teachers id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.teachers ALTER COLUMN id SET DEFAULT nextval('public.teachers_id_seq'::regclass);


--
-- Name: template_lessons id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.template_lessons ALTER COLUMN id SET DEFAULT nextval('public.template_lessons_id_seq'::regclass);


--
-- Name: template_weeks id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.template_weeks ALTER COLUMN id SET DEFAULT nextval('public.template_weeks_id_seq'::regclass);


--
-- Data for Name: lessons; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.lessons (id, day, period, group_name, subject, teacher, room) FROM stdin;
3	1-ПОНЕДЕЛЬНИК	5	БД-11	Английский язык	Гончарук К.В	301
4	1-ПОНЕДЕЛЬНИК	3	БД-11	Английский язык	Гончарук К.В	301
\.


--
-- Data for Name: rooms; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.rooms (id, number) FROM stdin;
1	303
2	305
3	308
4	408
5	407
6	306
7	405
8	301
9	403
10	309
11	406
\.


--
-- Data for Name: student_groups; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.student_groups (id, name) FROM stdin;
2	БД-11
3	Ю-21
4	Ю-22
5	БД-21
6	ИС-21
9	ИС-31
10	ИС-32
12	ГД-31
13	ГД-21
14	Ю-11
15	Ю-12
16	ИС-11
17	ГД-11
\.


--
-- Data for Name: subjects; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.subjects (id, title) FROM stdin;
1	Внедрение и поддержка компьютерных систем
2	Английский язык
3	Стандартизация, сертификация и техническое  документоведение
4	Математическое моделирование
6	День подготовки к экзамену
7	Информационный дизайн и медиа (Аббасова З.Х.)
8	МДК 02.01 Судоустройство и правоохранительные органы (Мартынчук В.П.)
9	Учебная практика 01.01 (Дуркина Е.И.)
10	Профессиональная речь юриста
11	День самостоятельных занятий
12	Учебная практика 01.03  (Дуркина Е.И.)
13	Разработка программных модулей
14	Основы учебно-исследовательской деятельности
15	Физика
16	История
17	Учебные сборы
18	Литература
19	Биология
20	Математика
21	Основы безопасности и защиты Родины
22	Экология
23	Учебные сборы                     История
24	Химия                                     Учебные  сборы
\.


--
-- Data for Name: teachers; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.teachers (id, name) FROM stdin;
1	Гончарук К.В
2	Морохин А.Н.
3	Иванов И.И.
4	Смирнов С.С.
5	Петухов В.В.
6	Кирпичев А.Л.
7	Попов Н.А.
\.


--
-- Data for Name: template_lessons; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.template_lessons (id, slot, day, period, group_name, subject, teacher, room) FROM stdin;
1	1	1-ПОНЕДЕЛЬНИК	5	БД-11	Английский язык	Гончарук К.В	301
\.


--
-- Data for Name: template_weeks; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.template_weeks (id, slot, week_start) FROM stdin;
1	0	11.05.26
2	1	11.05.26
\.


--
-- Name: lessons_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.lessons_id_seq', 4, true);


--
-- Name: rooms_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.rooms_id_seq', 11, true);


--
-- Name: student_groups_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.student_groups_id_seq', 17, true);


--
-- Name: subjects_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.subjects_id_seq', 31, true);


--
-- Name: teachers_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.teachers_id_seq', 7, true);


--
-- Name: template_lessons_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.template_lessons_id_seq', 1, true);


--
-- Name: template_weeks_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.template_weeks_id_seq', 2, true);


--
-- Name: lessons lessons_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lessons
    ADD CONSTRAINT lessons_pkey PRIMARY KEY (id);


--
-- Name: rooms rooms_number_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.rooms
    ADD CONSTRAINT rooms_number_key UNIQUE (number);


--
-- Name: rooms rooms_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.rooms
    ADD CONSTRAINT rooms_pkey PRIMARY KEY (id);


--
-- Name: student_groups student_groups_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_groups
    ADD CONSTRAINT student_groups_name_key UNIQUE (name);


--
-- Name: student_groups student_groups_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.student_groups
    ADD CONSTRAINT student_groups_pkey PRIMARY KEY (id);


--
-- Name: subjects subjects_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.subjects
    ADD CONSTRAINT subjects_pkey PRIMARY KEY (id);


--
-- Name: subjects subjects_title_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.subjects
    ADD CONSTRAINT subjects_title_key UNIQUE (title);


--
-- Name: teachers teachers_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.teachers
    ADD CONSTRAINT teachers_name_key UNIQUE (name);


--
-- Name: teachers teachers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.teachers
    ADD CONSTRAINT teachers_pkey PRIMARY KEY (id);


--
-- Name: template_lessons template_lessons_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.template_lessons
    ADD CONSTRAINT template_lessons_pkey PRIMARY KEY (id);


--
-- Name: template_weeks template_weeks_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.template_weeks
    ADD CONSTRAINT template_weeks_pkey PRIMARY KEY (id);


--
-- Name: template_weeks template_weeks_slot_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.template_weeks
    ADD CONSTRAINT template_weeks_slot_key UNIQUE (slot);


--
-- Name: ix_lessons_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_lessons_id ON public.lessons USING btree (id);


--
-- Name: ix_rooms_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_rooms_id ON public.rooms USING btree (id);


--
-- Name: ix_student_groups_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_student_groups_id ON public.student_groups USING btree (id);


--
-- Name: ix_subjects_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_subjects_id ON public.subjects USING btree (id);


--
-- Name: ix_teachers_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_teachers_id ON public.teachers USING btree (id);


--
-- Name: ix_template_lessons_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_template_lessons_id ON public.template_lessons USING btree (id);


--
-- Name: ix_template_weeks_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_template_weeks_id ON public.template_weeks USING btree (id);


--
-- PostgreSQL database dump complete
--

\unrestrict A6ngTttccK1aezU5GBkH5l8PbqerQVwKCAhKMbIqENNwWNEBqnUKoVovVtcZ4vr

