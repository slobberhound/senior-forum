FROM php:8.2-fpm

# Install dependeencies required by Flarum
RUN apt-get update && apt-get install -y \
	curl \
	git \
	unzip \
	libpng-dev \
	libjpeg-dev \
	libfreetype6-dev \
	libonig-dev \
	libxml2-dev \
	libzip-dev \
	&& docker-php-ext-configure gd --with-freetype --with-jpeg \
	&& docker-php-ext-install -j$(nproc) pdo_mysql mbstring exif pcntl bcmath gd zip

# Install Composer
COPY --from=composer:latest /usr/bin/composer /usr/bin/composer

# set working directory
WORKDIR /var/www/flarum

# permissions
RUN chown -R www-data:www-data /var/www/flarum

CMD ["php-fpm"]

