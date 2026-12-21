#include "httplib.h"
#include "formats.h"
#include <algorithm>
#include <filesystem>

using namespace httplib;

void fail(Response& res, int code, string message) {
    res.status = code;
    res.set_content("{\"error\":\"" + message + "\",\"code\":" + to_string(code) + "}", "application/json");
}

string normalize(string ext) {
    for (char& c : ext) c = static_cast<char>(tolower(static_cast<unsigned char>(c)));
    return ext == "jpeg" ? "jpg" : ext;
}

int main(int argc, char** argv) {
    Server server;
    std::filesystem::create_directories("uploads");
    std::filesystem::create_directories("results");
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
        if (!formats.count(source)) return fail(res, 415, "Формат не поддерживается");
        res.set_content("{\"extension\":\"" + source + "\"}", "application/json");
    });
    return server.listen("127.0.0.1", argc > 1 ? atoi(argv[1]) : 8080) ? 0 : 1;
}
