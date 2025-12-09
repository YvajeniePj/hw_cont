-- Функция для изменения владельца таблицы на postgres
CREATE OR REPLACE FUNCTION public.change_table_owner()
RETURNS event_trigger
LANGUAGE plpgsql
AS $$
DECLARE
    obj record;
BEGIN
    FOR obj IN SELECT * FROM pg_event_trigger_ddl_commands()
    WHERE command_tag = 'CREATE TABLE'
    LOOP
        EXECUTE format('ALTER TABLE %s OWNER TO postgres', obj.object_identity);
    END LOOP;
END;
$$;

-- Создать триггер события
DROP EVENT TRIGGER IF EXISTS set_table_owner_trigger;
CREATE EVENT TRIGGER set_table_owner_trigger
ON ddl_command_end
WHEN TAG IN ('CREATE TABLE')
EXECUTE FUNCTION public.change_table_owner();

