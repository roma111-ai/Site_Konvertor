#include "httplib.h"
#include "formats.h"
#include "signature.h"
#include "tasks.h"

using namespace httplib;

void fail(Response& res, int code, string message) {
    res.status = code;
    res.set_content("{\"error\":\"" + message + "\",\"code\":" + to_string(code) + "}", "application/json");
}

string normalize(string ext) {
    for (char& c : ext) c = static_cast<char>(tolower(static_cast<unsigned char>(c)));
    return ext == "jpeg" ? "jpg" : ext;
}

string encoded_name(const string& name) {
    string out;
    for (unsigned char c : name) {
        out += '%';
        out += "0123456789ABCDEF"[c >> 4];
        out += "0123456789ABCDEF"[c & 15];
    }
    return out;
}

int main(int argc, char** argv) {
    Server server;
    Tasks tasks;
    constexpr size_t limit = 50 * 1024 * 1024;
    server.set_payload_max_length(limit + 65536);
    server.set_mount_point("/", "frontend");
    server.set_error_handler([](const Request&, Response& res) {
        if (res.body.empty()) fail(res, res.status, res.status == 413 ?
            "Файл больше 50 МБ" : "Запрос не выполнен");
    });
    server.Get("/api/ping", [](const Request&, Response& res) {
        res.set_content("{\"ok\":true}", "application/json");
    });
    server.Get("/api/formats", [](const Request&, Response& res) {
        res.set_content(formats_json(), "application/json");
    });
    server.Post("/api/convert", [&](const Request& req, Response& res) {
        if (req.files.count("file") != 1)
            return fail(res, 400, "Выберите один файл");
        const auto& file = req.files.find("file")->second;
        if (file.content.empty()) return fail(res, 400, "Файл пуст");
        if (file.content.size() > limit) return fail(res, 413, "Файл больше 50 МБ");
        auto name = file.filename.substr(file.filename.find_last_of("/\\") + 1);
        auto dot = name.rfind('.');
        if (dot == string::npos || !dot || name.size() > 512)
            return fail(res, 400, "Проверьте имя и расширение файла");
        auto source = normalize(name.substr(dot + 1));
        auto field = [&](string key, string fallback) {
            return req.has_file(key) ? req.get_file_value(key).content : fallback;
        };
        auto target = normalize(field("format", ""));
        if (!formats.count(source)) return fail(res, 415, "Формат не поддерживается");
        const auto& allowed = formats.at(source);
        if (find(allowed.begin(), allowed.end(), target) == allowed.end())
            return fail(res, 400, "Недоступный формат результата");
        if (!valid_signature(source, file.content))
            return fail(res, 415, "Содержимое файла не соответствует расширению");
        auto duration = field("duration", "10");
        auto direction = field("direction", "rows");
        if ((duration != "5" && duration != "10" && duration != "30") ||
            (direction != "rows" && direction != "columns"))
            return fail(res, 400, "Проверьте настройки звука");
        auto id = uuid();
        Task task{id, "uploads/" + id + "." + source, target, "results/" + id + "." + target,
                  name.substr(0, dot) + "." + target, duration, direction};
        ofstream input(task.input, ios::binary);
        input.write(file.content.data(), file.content.size());
        input.close();
        if (!input) {
            error_code ec;
            fs::remove(task.input, ec);
            return fail(res, 500, "Не удалось сохранить файл");
        }
        tasks.submit(task);
        res.set_content("{\"task_id\":\"" + id + "\"}", "application/json");
    });
    server.Get(R"(/api/status/([^/]+))", [&](const Request& req, Response& res) {
        auto job = tasks.get(req.matches[1].str());
        if (job.id.empty()) return fail(res, 404, "Задача не найдена или истекла");
        string json = "{\"status\":\"" + job.status + "\",\"progress\":" + to_string(job.progress);
        if (job.status == "error") json += ",\"error\":\"Не удалось обработать файл. Проверьте содержимое и лимиты.\"";
        res.set_header("Cache-Control", "no-store");
        res.set_content(json + "}", "application/json");
    });
    server.Get(R"(/api/download/([^/]+))", [&](const Request& req, Response& res) {
        auto job = tasks.get(req.matches[1].str());
        if (job.id.empty()) return fail(res, 404, "Файл не найден или истёк срок хранения");
        if (job.status != "done") return fail(res, 409, "Результат ещё не готов");
        res.set_header("Content-Disposition", "attachment; filename=\"result." + job.target +
                       "\"; filename*=UTF-8''" + encoded_name(job.filename));
        res.set_file_content(job.output, "application/octet-stream");
    });
    return server.listen("127.0.0.1", argc > 1 ? atoi(argv[1]) : 8080) ? 0 : 1;
}
