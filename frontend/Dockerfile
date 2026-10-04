FROM nginx:1.28-alpine

# При старте nginx подставляет переменные окружения в *.template и кладет результат в /etc/nginx/conf.d/
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY public/ /usr/share/nginx/html/
