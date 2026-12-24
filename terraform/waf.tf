# GitHub publishes its egress ranges at api.github.com/meta. Camo requests
# come from the "hooks" ranges (seen in WAF samples, e.g. 9.234.106.48/28).
# Not "actions": those are shared cloud runners anyone can use.
data "http" "github_meta" {
  url = "https://api.github.com/meta"

  request_headers = {
    Accept = "application/vnd.github+json"
  }
}

locals {
  github_hooks_ranges = jsondecode(data.http.github_meta.response_body).hooks
  github_hooks_v4     = [for c in local.github_hooks_ranges : c if !strcontains(c, ":")]
  github_hooks_v6     = [for c in local.github_hooks_ranges : c if strcontains(c, ":")]
}

resource "aws_wafv2_ip_set" "github_v4" {
  name               = "${var.project_name}-github-v4"
  description        = "GitHub hooks egress ranges IPv4 from api.github.com/meta"
  scope              = "CLOUDFRONT"
  ip_address_version = "IPV4"
  addresses          = local.github_hooks_v4

  tags = {
    Project = var.project_name
  }
}

resource "aws_wafv2_ip_set" "github_v6" {
  name               = "${var.project_name}-github-v6"
  description        = "GitHub hooks egress ranges IPv6 from api.github.com/meta"
  scope              = "CLOUDFRONT"
  ip_address_version = "IPV6"
  addresses          = local.github_hooks_v6

  tags = {
    Project = var.project_name
  }
}

# WAF Web ACL must be in us-east-1 for CloudFront (scope = CLOUDFRONT).
# The provider is already configured for us-east-1 in providers.tf.
resource "aws_wafv2_web_acl" "this" {
  name        = "${var.project_name}-waf"
  description = "WAF for ${var.project_name} CloudFront distribution"
  scope       = "CLOUDFRONT"

  default_action {
    allow {}
  }

  # Rule 1: rate limit per source IP to bound amplification / denial-of-wallet.
  # >300 requests per 5-minute window from a single IP triggers a block.
  rule {
    name     = "RateLimitPerIp"
    priority = 1

    action {
      block {}
    }

    statement {
      rate_based_statement {
        limit              = 300
        aggregate_key_type = "IP"
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.project_name}-rate-limit-per-ip"
      sampled_requests_enabled   = true
    }
  }

  # Rule 2: block known malicious IPs (AWS-curated reputation list).
  rule {
    name     = "AWSManagedRulesAmazonIpReputationList"
    priority = 2

    override_action {
      none {}
    }

    statement {
      managed_rule_group_statement {
        vendor_name = "AWS"
        name        = "AWSManagedRulesAmazonIpReputationList"
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.project_name}-ip-reputation"
      sampled_requests_enabled   = true
    }
  }

  # Rule 3: block anonymous / VPN / Tor exit nodes.
  rule {
    name     = "AWSManagedRulesAnonymousIpList"
    priority = 3

    override_action {
      none {}
    }

    statement {
      managed_rule_group_statement {
        vendor_name = "AWS"
        name        = "AWSManagedRulesAnonymousIpList"

        # GitHub serves README images through its camo proxy, which runs on
        # hosting-provider IPs. This rule only counts (labels) here; rule 4
        # blocks the labelled requests unless they come from GitHub.
        # AnonymousIPList (VPNs, proxies, Tor) still blocks.
        rule_action_override {
          name = "HostingProviderIPList"
          action_to_use {
            count {}
          }
        }
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.project_name}-anonymous-ip"
      sampled_requests_enabled   = true
    }
  }

  # Rule 4: block hosting-provider IPs (labelled by rule 3) except GitHub's
  # own egress ranges, which is where the camo image proxy fetches from.
  rule {
    name     = "BlockHostingProvidersExceptGitHub"
    priority = 4

    action {
      block {}
    }

    statement {
      and_statement {
        statement {
          label_match_statement {
            scope = "LABEL"
            key   = "awswaf:managed:aws:anonymous-ip-list:HostingProviderIPList"
          }
        }
        statement {
          not_statement {
            statement {
              or_statement {
                statement {
                  ip_set_reference_statement {
                    arn = aws_wafv2_ip_set.github_v4.arn
                  }
                }
                statement {
                  ip_set_reference_statement {
                    arn = aws_wafv2_ip_set.github_v6.arn
                  }
                }
              }
            }
          }
        }
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.project_name}-hosting-provider"
      sampled_requests_enabled   = true
    }
  }

  # Rule 5: block known bad inputs (log4j, SQLi patterns, etc.).
  rule {
    name     = "AWSManagedRulesKnownBadInputsRuleSet"
    priority = 5

    override_action {
      none {}
    }

    statement {
      managed_rule_group_statement {
        vendor_name = "AWS"
        name        = "AWSManagedRulesKnownBadInputsRuleSet"
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.project_name}-known-bad-inputs"
      sampled_requests_enabled   = true
    }
  }

  visibility_config {
    cloudwatch_metrics_enabled = true
    metric_name                = "${var.project_name}-waf"
    sampled_requests_enabled   = true
  }

  tags = {
    Project = var.project_name
  }
}
