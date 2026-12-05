CREATE DATABASE auravision;

CREATE SCHEMA IF NOT EXISTS public;

CREATE TABLE public.usuarios (
    id_usuario bigserial NOT NULL,
    nombre varchar(80) NOT NULL,
    apellido varchar(80) NOT NULL,
    fecha_creacion timestamptz NOT NULL DEFAULT now(),
    estado boolean NOT NULL DEFAULT true,
    PRIMARY KEY (id_usuario)
);

CREATE TABLE public.dispositivos (
    id_dispositivo bigserial NOT NULL,
    id_usuario_fk bigint NOT NULL,
    nombre varchar(80) NOT NULL,
    codigo_dispositivo varchar(80) NOT NULL UNIQUE,
    p_bateria int CHECK (p_bateria BETWEEN 0 AND 100),
    tiempo_restante_min int CHECK (tiempo_restante_min >= 0),
    estado_conexion varchar(20) NOT NULL DEFAULT 'desconectado',
    fecha_registro timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (id_dispositivo)
);

CREATE TABLE public.configuraciones (
    id_configuracion bigserial NOT NULL,
    id_usuario_fk bigint NOT NULL UNIQUE,
    intensidad_haptica int NOT NULL CHECK (intensidad_haptica BETWEEN 0 AND 100),
    volumen_audio int NOT NULL CHECK (volumen_audio BETWEEN 0 AND 100),
    modo_audio varchar(20) NOT NULL,
    auto_conexion boolean NOT NULL DEFAULT true,
    fecha_actualizado timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (id_configuracion)
);

CREATE TABLE public.sensores (
    id_sensor bigserial NOT NULL,
    id_dispositivo_fk bigint NOT NULL,
    tipo_sensor varchar(30) NOT NULL,
    ubicacion varchar(30) NOT NULL,
    estado varchar(20) NOT NULL DEFAULT 'activo',
    rango_min_cm numeric(6,2),
    rango_max_cm numeric(6,2),
    fecha_registro timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (id_sensor),
    CONSTRAINT chk_sensores_rango
        CHECK (
            rango_min_cm IS NULL OR
            rango_max_cm IS NULL OR
            rango_min_cm <= rango_max_cm
        )
);

CREATE TABLE public.registro_sensores (
    id_registro bigserial NOT NULL,
    id_sensor_fk bigint NOT NULL,
    valor numeric(10,2) NOT NULL,
    unidad varchar(20) NOT NULL,
    es_anomala boolean NOT NULL DEFAULT false,
    fecha_hora timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (id_registro)
);

CREATE TABLE public.alertas (
    id_alerta bigserial NOT NULL,
    id_dispositivo_fk bigint NOT NULL,
    id_sensor_fk bigint,
    tipo_alerta varchar(30) NOT NULL,
    mensaje text NOT NULL,
    severidad varchar(15) NOT NULL,
    atendida boolean NOT NULL DEFAULT false,
    fecha_hora timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (id_alerta),
    CONSTRAINT chk_alertas_severidad
        CHECK (severidad IN ('baja', 'media', 'alta'))
);

CREATE TABLE public.estado_componentes (
    id_estado bigserial NOT NULL,
    id_dispositivo_fk bigint NOT NULL,
    componente varchar(40) NOT NULL,
    estado varchar(20) NOT NULL,
    descripcion text,
    fecha_hora timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (id_estado),
    CONSTRAINT chk_estado_componentes_estado
        CHECK (estado IN ('ok', 'falla', 'desconectado'))
);

ALTER TABLE public.dispositivos
ADD CONSTRAINT fk_dispositivos_id_usuario_fk_usuarios_id_usuario
FOREIGN KEY (id_usuario_fk)
REFERENCES public.usuarios (id_usuario)
ON DELETE CASCADE;

ALTER TABLE public.configuraciones
ADD CONSTRAINT fk_configuraciones_id_usuario_fk_usuarios_id_usuario
FOREIGN KEY (id_usuario_fk)
REFERENCES public.usuarios (id_usuario)
ON DELETE CASCADE;

ALTER TABLE public.sensores
ADD CONSTRAINT fk_sensores_id_dispositivo_fk_dispositivos_id_dispositivo
FOREIGN KEY (id_dispositivo_fk)
REFERENCES public.dispositivos (id_dispositivo)
ON DELETE CASCADE;

ALTER TABLE public.registro_sensores
ADD CONSTRAINT fk_registro_sensores_id_sensor_fk_sensores_id_sensor
FOREIGN KEY (id_sensor_fk)
REFERENCES public.sensores (id_sensor)
ON DELETE CASCADE;

ALTER TABLE public.alertas
ADD CONSTRAINT fk_alertas_id_dispositivo_fk_dispositivos_id_dispositivo
FOREIGN KEY (id_dispositivo_fk)
REFERENCES public.dispositivos (id_dispositivo)
ON DELETE CASCADE;

ALTER TABLE public.alertas
ADD CONSTRAINT fk_alertas_id_sensor_fk_sensores_id_sensor
FOREIGN KEY (id_sensor_fk)
REFERENCES public.sensores (id_sensor)
ON DELETE SET NULL;

ALTER TABLE public.estado_componentes
ADD CONSTRAINT fk_estado_componentes_id_dispositivo_fk_dispositivos_id_dispositivo
FOREIGN KEY (id_dispositivo_fk)
REFERENCES public.dispositivos (id_dispositivo)
ON DELETE CASCADE;

-- PRUEBAS INSERT
-- USUARIOS
INSERT INTO public.usuarios (nombre, apellido, fecha_creacion, estado)
VALUES
('Juan', 'Pérez', now(), true),
('María', 'González', now(), true),
('Carlos', 'Soto', now(), true);

-- DISPOSITIVOS
INSERT INTO public.dispositivos (id_usuario_fk, nombre, codigo_dispositivo, p_bateria, tiempo_restante_min, estado_conexion, fecha_registro)
VALUES
(1, 'AuraVisión Prototipo 1', 'AV-001', 87, 180, 'conectado', now()),
(1, 'AuraVisión Prototipo 2', 'AV-002', 52, 95, 'desconectado', now()),
(2, 'AuraVisión Demo', 'AV-003', 100, 240, 'conectado', now());

-- CONFIGURACIONES
INSERT INTO public.configuraciones (id_usuario_fk, intensidad_haptica, volumen_audio, modo_audio, auto_conexion, fecha_actualizado)
VALUES
(1, 70, 60, 'mixto', true, now()),
(2, 80, 40, 'haptico', true, now()),
(3, 50, 75, 'audio', false, now());

-- SENSORES
INSERT INTO public.sensores (id_dispositivo_fk, tipo_sensor, ubicacion, estado, rango_min_cm, rango_max_cm, fecha_registro)
VALUES
(1, 'ultrasonido', 'frontal', 'activo', 50.00, 200.00, now()),
(1, 'ultrasonido', 'izquierdo', 'activo', 50.00, 200.00, now()),
(1, 'imu', 'central', 'activo', NULL, NULL, now()),
(2, 'ultrasonido', 'frontal', 'activo', 50.00, 150.00, now()),
(3, 'ultrasonido', 'frontal', 'activo', 50.00, 180.00, now());

-- REGISTRO_SENSORES
INSERT INTO public.registro_sensores (id_sensor_fk, valor, unidad, es_anomala, fecha_hora)
VALUES
(1, 120.50, 'cm', false, now()),
(1, 45.20, 'cm', true, now()),
(2, 88.00, 'cm', false, now()),
(3, 0.97, 'g', false, now()),
(4, 35.00, 'cm', true, now()),
(5, 160.00, 'cm', false, now());

-- ALERTAS
INSERT INTO public.alertas (id_dispositivo_fk, id_sensor_fk, tipo_alerta, mensaje, severidad, atendida, fecha_hora)
VALUES
(1, 2, 'obstaculo', 'Obstáculo detectado a la izquierda', 'media', false, now()),
(1, 1, 'obstaculo', 'Objeto detectado al frente', 'alta', false, now()),
(2, 4, 'obstaculo', 'Lectura fuera del rango esperado', 'alta', true, now()),
(3, NULL, 'bateria_baja', 'Nivel de batería bajo', 'media', false, now());

-- ESTADO_COMPONENTES
INSERT INTO public.estado_componentes (id_dispositivo_fk, componente, estado, descripcion, fecha_hora)
VALUES
(1, 'sensor_ultrasonido_frontal', 'ok', 'Operando dentro de parámetros normales', now()),
(1, 'motor_haptico_izquierdo', 'ok', 'Respuesta correcta', now()),
(1, 'bateria', 'ok', 'Carga estable', now()),
(2, 'sensor_ultrasonido_frontal', 'falla', 'No responde o entrega valores erráticos', now()),
(3, 'modulo_audio', 'desconectado', 'Sin comunicación con el componente', now());