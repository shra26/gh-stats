locals {
  lambda_origin_id = "${var.project_name}-lambda-origin"
}

# OAC for Lambda Function URLs (origin_type = "lambda", signing = always/sigv4).
# This is the Lambda equivalent of the S3 OAC in besa-home/terraform/cloudfront.tf.
# Cache policy: key on path + whitelisted query params only (no headers, no cookies).
# Whitelist prevents cache-busting via arbitrary params while covering all known card params.
# min_ttl=0 lets the origin set short TTLs (e.g. max-age=600 for error cards).
# max_ttl=864000 accommodates the longest per-card TTL (pin / top-langs at 864000 s).
resource "aws_cloudfront_cache_policy" "this" {
  name    = "${var.project_name}-cache-policy"
  comment = "Cache by path + whitelisted query params; no headers or cookies forwarded"

  min_ttl     = 0
  default_ttl = 86400
  max_ttl     = 864000

  parameters_in_cache_key_and_forwarded_to_origin {
    enable_accept_encoding_gzip   = true
    enable_accept_encoding_brotli = true

    # Only known card params are in the cache key; unknown params are dropped, so
    # random extra params cannot bust the cache and force Lambda/GitHub API calls.
    query_strings_config {
      query_string_behavior = "whitelist"
      query_strings {
        items = [
          "api_domain",
          "bg_color",
          "border_color",
          "border_radius",
          "cache_seconds",
          "card_width",
          "commits_year",
          "count_private",
          "count_weight",
          "custom_title",
          "description_lines_count",
          "disable_animations",
          "display_format",
          "exclude_repo",
          "hide",
          "hide_border",
          "hide_progress",
          "hide_rank",
          "hide_title",
          "icon_color",
          "id",
          "include_all_commits",
          "langs_count",
          "layout",
          "line_height",
          "number_format",
          "number_precision",
          "rank_icon",
          "repo",
          "ring_color",
          "show",
          "show_icons",
          "show_owner",
          "size_weight",
          "stats_format",
          "text_bold",
          "text_color",
          "theme",
          "title_color",
          "username",
        ]
      }
    }

    headers_config {
      header_behavior = "none"
    }

    cookies_config {
      cookie_behavior = "none"
    }
  }
}

# Origin request policy: forward all query strings to the origin so the Lambda
# receives params that may not be in the cache key whitelist (for future-proofing).
# Never forward Host or cookies -- that breaks the Function URL and shatters the cache.
resource "aws_cloudfront_origin_request_policy" "this" {
  name    = "${var.project_name}-origin-request-policy"
  comment = "Forward all query strings to Lambda; no headers or cookies"

  query_strings_config {
    query_string_behavior = "all"
  }

  headers_config {
    header_behavior = "none"
  }

  cookies_config {
    cookie_behavior = "none"
  }
}

resource "aws_cloudfront_distribution" "this" {
  enabled     = true
  comment     = "${var.project_name} Lambda card renderer"
  price_class = "PriceClass_All"
  aliases     = [local.domain_name]
  web_acl_id  = aws_wafv2_web_acl.this.arn

  origin {
    origin_id   = local.lambda_origin_id
    domain_name = replace(replace(aws_apigatewayv2_api.this.api_endpoint, "https://", ""), "/", "")

    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }

  default_cache_behavior {
    allowed_methods  = ["GET", "HEAD"]
    cached_methods   = ["GET", "HEAD"]
    target_origin_id = local.lambda_origin_id

    viewer_protocol_policy   = "redirect-to-https"
    compress                 = true
    cache_policy_id          = aws_cloudfront_cache_policy.this.id
    origin_request_policy_id = aws_cloudfront_origin_request_policy.this.id
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    acm_certificate_arn      = data.aws_acm_certificate.wildcard.arn
    ssl_support_method       = "sni-only"
    minimum_protocol_version = "TLSv1.2_2021"
  }

  tags = {
    Project = var.project_name
  }
}
