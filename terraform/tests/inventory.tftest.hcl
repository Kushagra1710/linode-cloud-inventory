mock_provider "linode" {}

variables {
  ssh_public_key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFh test-only"
}

run "plans_one_tagged_inventory_instance" {
  command = plan

  assert {
    condition     = output.instance_label == "inventory-demo"
    error_message = "The inventory label must match the CLI demo."
  }

  assert {
    condition     = linode_instance.inventory_demo.region == "in-maa" && contains(linode_instance.inventory_demo.tags, "inventory-demo")
    error_message = "The instance must plan with the expected region and inventory tag."
  }

  assert {
    condition     = length(linode_instance.inventory_demo.authorized_keys) == 1
    error_message = "One SSH public key must be configured."
  }
}

run "rejects_invalid_ssh_key" {
  command = plan

  variables {
    ssh_public_key = "invalid-key"
  }

  expect_failures = [var.ssh_public_key]
}
