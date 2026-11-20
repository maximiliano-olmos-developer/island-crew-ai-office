# Centralita de ISLAND CREW AI OFFICE: Asterisk (GPL-2.0) sobre Alpine Linux. Gratis.
FROM alpine:3.21
RUN apk add --no-cache asterisk asterisk-curl asterisk-sounds-moh asterisk-sounds-en tzdata \
 && mkdir -p /var/spool/asterisk/monitor/ico /var/lib/asterisk/sounds/ico /etc/asterisk/ico \
 && rm -f /etc/asterisk/sip.conf /etc/asterisk/iax.conf
COPY conf/ /etc/asterisk/
# Comprobación en la construcción: los módulos imprescindibles existen
RUN ls /usr/lib/asterisk/modules/app_audiosocket.so /usr/lib/asterisk/modules/res_audiosocket.so \
       /usr/lib/asterisk/modules/func_curl.so /usr/lib/asterisk/modules/res_pjsip.so /usr/lib/asterisk/modules/app_queue.so
ENV TZ=Atlantic/Canary
EXPOSE 5060/udp 10000-10099/udp
CMD ["asterisk", "-f", "-vvv", "-n"]
